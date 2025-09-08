import json
import threading
import pigpio
import time
import sys
import RPi.GPIO as GPIO
import firebase_admin
from firebase_admin import credentials, firestore
from flask import Flask, request, render_template, jsonify
import requests
import logging
import os
from datetime import datetime
import google.api_core.exceptions
from queue import Queue
# from watchdog_timer import WatchdogTimer
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()
transaction_queue = Queue()

# GPIO Pins for Two Wiegand RFID Readers
D0_PIN_1 = int(os.environ.get('D0_PIN_1', 18))  # Wiegand Data 0 (Reader 1 - Green)
D1_PIN_1 = int(os.environ.get('D1_PIN_1', 23))  # Wiegand Data 1 (Reader 1 - White)
D0_PIN_2 = int(os.environ.get('D0_PIN_2', 19))  # Wiegand Data 0 (Reader 2 - Green)
D1_PIN_2 = int(os.environ.get('D1_PIN_2', 24))  # Wiegand Data 1 (Reader 2 - White)

# GPIO Pins for Two Relays
RELAY_1 = int(os.environ.get('RELAY_1', 25))  # Relay for Reader 1
RELAY_2 = int(os.environ.get('RELAY_2', 26))  # Relay for Reader 2

# File Paths
BASE_DIR = os.environ.get('BASE_DIR', '/home/easypark')
USER_DATA_FILE = os.path.join(BASE_DIR, "users.json")
BLOCKED_USERS_FILE = os.path.join(BASE_DIR, "blocked_users.json")
TRANSACTION_CACHE_FILE = os.path.join(BASE_DIR, "transactions_cache.json")
FIREBASE_CRED_FILE = os.environ.get('FIREBASE_CRED_FILE', "service.json")

# Ensure base directory exists
os.makedirs(BASE_DIR, exist_ok=True)

# Initialize Flask App
app = Flask(__name__, static_folder='static')
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-change-this')

# Simple API key authentication
API_KEY = os.environ.get('API_KEY', 'your-api-key-change-this')

def require_api_key(f):
    """Decorator to require API key for sensitive endpoints"""
    def decorated_function(*args, **kwargs):
        api_key = request.args.get('api_key') or request.headers.get('X-API-Key')
        if api_key != API_KEY:
            return jsonify({"status": "error", "message": "Invalid API key"}), 401
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

# Logging Setup
LOG_FILE = os.environ.get('LOG_FILE', 'rfid_system.log')
LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
logging.basicConfig(filename=LOG_FILE, level=getattr(logging, LOG_LEVEL), format="%(asctime)s - %(message)s")

# Initialize Firebase
db = None
try:
    cred = credentials.Certificate(FIREBASE_CRED_FILE)
    firebase_admin.initialize_app(cred)
    db = firestore.client()
    logging.info("Firebase initialized successfully.")
except FileNotFoundError:
    logging.error(f"Firebase credentials file not found: {FIREBASE_CRED_FILE}")
except Exception as e:
    logging.error(f"Error initializing Firebase: {str(e)}")
    db = None  # Set to None when Firebase is unavailable

# GPIO Setup for Relays with error handling
try:
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(RELAY_1, GPIO.OUT)
    GPIO.setup(RELAY_2, GPIO.OUT)
    GPIO.output(RELAY_1, GPIO.HIGH)  # Default relay 1 closed
    GPIO.output(RELAY_2, GPIO.HIGH)  # Default relay 2 closed
    logging.info("GPIO relays initialized successfully.")
except Exception as e:
    logging.error(f"Error initializing GPIO relays: {str(e)}")
    # Continue without relay functionality

relay_status = 0

# Initialize pigpio with error handling
pi = None
try:
    pi = pigpio.pi()
    if not pi.connected:
        logging.warning("Unable to connect to pigpio daemon. RFID readers will be disabled.")
        pi = None
    else:
        print("pigpio connected")
        logging.info("Pigpio connected successfully.")
except Exception as e:
    logging.error(f"Error initializing pigpio: {str(e)}")
    pi = None


def restart_program():
    logging.error("Critical failure! Restarting the program...")
    python = sys.executable
    os.execl(python, python, *sys.argv)


def is_internet_available():
    """Checks if the device is connected to the internet."""
    retries = int(os.environ.get('INTERNET_CHECK_RETRIES', 3))
    timeout = int(os.environ.get('INTERNET_CHECK_TIMEOUT', 5))
    
    for i in range(retries):
        try:
            # Try multiple reliable endpoints
            endpoints = [
                "https://8.8.8.8",
                "https://1.1.1.1", 
                "https://www.google.com"
            ]
            
            for endpoint in endpoints:
                try:
                    response = requests.get(endpoint, timeout=timeout)
                    if response.status_code == 200:
                        return True
                except (requests.exceptions.ReadTimeout, requests.exceptions.ConnectionError):
                    continue
                    
        except Exception as e:
            logging.debug(f"Internet check attempt {i+1} failed: {str(e)}")
            if i < retries - 1:  # Don't sleep on last attempt
                time.sleep(2)
    
    logging.debug("No internet connection available")
    return False

class ScanRateLimiter:
    def __init__(self, delay_seconds=60):
        self.last_seen = {}
        self.delay = delay_seconds

    def should_process(self, card_number):
        current_time = time.time()
        if card_number not in self.last_seen or current_time - self.last_seen[card_number] >= self.delay:
            self.last_seen[card_number] = current_time
            return True
        return False


#  Wiegand Decoder Class
class WiegandDecoder:
    def __init__(self, pi, d0, d1, callback, timeout_ms=25):
        self.pi = pi
        self.d0 = d0
        self.d1 = d1
        self.callback = callback
        self.timeout_ms = timeout_ms

        self.value = 0
        self.bits = 0
        self.last_tick = None

        pi.set_mode(d0, pigpio.INPUT)
        pi.set_mode(d1, pigpio.INPUT)
        pi.set_pull_up_down(d0, pigpio.PUD_UP)
        pi.set_pull_up_down(d1, pigpio.PUD_UP)

        self.cb0 = pi.callback(d0, pigpio.FALLING_EDGE, self._handle_d0)
        self.cb1 = pi.callback(d1, pigpio.FALLING_EDGE, self._handle_d1)

    def _handle_d0(self, gpio, level, tick):
        self._process_bit(0, tick)

    def _handle_d1(self, gpio, level, tick):
        self._process_bit(1, tick)

    def _process_bit(self, bit, tick):
        if self.last_tick is not None and pigpio.tickDiff(self.last_tick, tick) > self.timeout_ms * 1000:
            self.value = 0
            self.bits = 0

        self.value = (self.value << 1) | bit
        self.bits += 1
        self.last_tick = tick

        if self.bits == 26:
            self.callback(self.bits, self.value)
            self.value = 0
            self.bits = 0


#  Load Blocked Users
def load_blocked_users():
    try:
        with open(BLOCKED_USERS_FILE, "r") as file:
            return json.load(file)
    except FileNotFoundError:
        return {}


#  Save Blocked Users
def save_blocked_users(users):
    with open(BLOCKED_USERS_FILE, "w") as file:
        json.dump(users, file, indent=4)


@app.route("/")
def home():
    return render_template("index.html")

@app.route("/status")
def system_status():
    """Get system status information"""
    try:
        status = {
            "system": "online",
            "timestamp": datetime.now().isoformat(),
            "components": {
                "firebase": db is not None,
                "pigpio": pi is not None and pi.connected if pi else False,
                "rfid_readers": wiegand1 is not None and wiegand2 is not None,
                "gpio": True,  # Assume GPIO is working if we got this far
                "internet": is_internet_available()
            },
            "files": {
                "users_file": os.path.exists(USER_DATA_FILE),
                "blocked_users_file": os.path.exists(BLOCKED_USERS_FILE),
                "transaction_cache": os.path.exists(TRANSACTION_CACHE_FILE)
            }
        }
        
        # Count cached transactions if file exists
        if status["files"]["transaction_cache"]:
            try:
                with open(TRANSACTION_CACHE_FILE, "r") as f:
                    cached_transactions = json.load(f)
                    status["cached_transactions_count"] = len(cached_transactions)
            except:
                status["cached_transactions_count"] = 0
        else:
            status["cached_transactions_count"] = 0
            
        return jsonify(status)
    except Exception as e:
        return jsonify({
            "system": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500


# API: Add User
@app.route("/add_user", methods=["GET"])
@require_api_key
def add_user():
    try:
        card_number = request.args.get("card_number")
        user_id = request.args.get("id")
        name = request.args.get("name")
        
        # Input validation
        if not card_number or not user_id or not name:
            return jsonify({"status": "error", "message": "Missing required parameters: card_number, id, name"}), 400
        
        if not card_number.isdigit():
            return jsonify({"status": "error", "message": "Card number must be numeric"}), 400
            
        user_data = {
            "id": user_id,
            "ref_id": request.args.get("ref_id", ""),
            "name": name,
            "card_number": card_number
        }

        users = load_local_users()
        users[card_number] = user_data
        save_local_users(users)
        if is_internet_available():
            try:
                db.collection("users").document(card_number).set(user_data)
            except google.api_core.exceptions.DeadlineExceeded:
                logging.warning(f"Firestore transaction timeout for card {card_number}")
            return jsonify({"status": "success", "message": "User added successfully!"})
    except Exception as e:
        return jsonify({"status": "error", "message": f"Error: {str(e)}"}), 500


# API: Delete User
@app.route("/delete_user", methods=["GET"])
@require_api_key
def delete_user():
    try:
        card_number = request.args.get("card_number")

        users = load_local_users()
        if card_number in users:
            del users[card_number]
            save_local_users(users)
            if is_internet_available():
                try:
                    db.collection("users").document(card_number).delete()
                except google.api_core.exceptions.DeadlineExceeded:
                    logging.warning(f"Firestore transaction timeout ....")
                return jsonify({"status": "success", "message": "User deleted successfully!"})
        else:
            return jsonify({"status": "error", "message": "User not found."}), 404
    except Exception as e:
        return jsonify({"status": "error", "message": f"Error: {str(e)}"}), 500


# API: Search User
@app.route("/search_user", methods=["GET"])
def search_user():
    try:
        user_id = request.args.get("id")
        users = load_local_users()
        results = [user for user in users.values() if user["id"] == user_id]

        return jsonify({"status": "success", "users": results}) if results else jsonify(
            {"status": "error", "message": "User not found"}), 404
    except Exception as e:
        return jsonify({"status": "error", "message": f"Error: {str(e)}"}), 500


@app.route("/relay", methods=["GET"])
@require_api_key
def relay():
    try:
        action = request.args.get("action")
        relay_num = request.args.get("relay")
        if relay_num not in ["1", "2"]:
            return jsonify({"status": "error", "message": "Invalid relay number"}), 400
        relay_num = int(relay_num)
        relay = RELAY_1 if relay_num == 1 else RELAY_2
        if action in ["open_hold", "close_hold", "normal_rfid"]:
            operate_relay(action, relay)
            return jsonify({"status": "success", "message": f"Relay action '{action}' executed!"})
        return jsonify({"status": "error", "message": "Invalid action"}), 400
    except Exception as e:
        logging.error(f"Error in relay control API : {str(e)}")
        return jsonify({"status": "error", "message": f"Error: {str(e)}"}), 500


# @app.route("/get_transactions", methods=["GET"])
# def get_transactions():
#     try:
#         transactions = [doc.to_dict() for doc in db.collection("transactions").stream()]
#         return jsonify(transactions)
#     except Exception as e:
#         return jsonify({"status": "error", "message": f"Error: {str(e)}"}), 500
# @app.route("/get_transactions", methods=["GET"])
# def get_transactions():
#     """Fetch the latest RFID access transactions from Firebase."""
#     try:
#         if db is None:
#             return jsonify({"status": "error", "message": "Firebase not initialized"}), 500
#
#         transactions = []
#         docs = db.collection("transactions").order_by("timestamp", direction=firestore.Query.DESCENDING).limit(10).stream()
#
#         for doc in docs:
#             transaction = doc.to_dict()
#             transactions.append({
#                 "card_number": transaction.get("card_number", "N/A"),
#                 "name": transaction.get("name", "Unknown"),
#                 "status": transaction.get("status", "Unknown"),
#                 "timestamp": transaction.get("timestamp").strftime("%Y-%m-%d %H:%M:%S") if "timestamp" in transaction else "N/A"
#             })
#
#         return jsonify(transactions if transactions else [{"message": "No recent transactions"}])
#
#     except Exception as e:
#         return jsonify({"status": "error", "message": f"Error fetching transactions: {str(e)}"}), 500

@app.route("/get_transactions", methods=["GET"])
def get_transactions():
    """Fetch the latest RFID access transactions from Firebase."""
    try:
        if db is None:
            return jsonify({"status": "error", "message": "Firebase not initialized"}), 500

        transactions = []
        if is_internet_available():
            try:
                docs = db.collection("transactions").order_by("timestamp", direction=firestore.Query.DESCENDING).limit(
                    10).stream()
            except google.api_core.exceptions.DeadlineExceeded:
                logging.warning(f"Firestore transaction timeout ....")
            #         if docs.exists:
            if any(docs):
                for doc in docs:
                    transaction = doc.to_dict()
                    transactions.append({
                        "card_number": transaction.get("card_number", "N/A"),
                        "name": transaction.get("name", "Unknown"),
                        "status": transaction.get("status", "Unknown"),
                        "timestamp": transaction.get("timestamp", time.time()),
                        # Use epoch time, or default to current time
                        "reader": transaction.get("reader", "Unknown")
                    })

            return jsonify(transactions if transactions else [{"message": "No recent transactions"}])

    except Exception as e:
        return jsonify({"status": "error", "message": f"Error fetching transactions: {str(e)}"}), 500


# Block User API
@app.route("/block_user", methods=["GET"])
@require_api_key
def block_user():
    try:
        card_number = request.args.get("card_number")
        blocked_users = load_blocked_users()
        blocked_users[card_number] = True
        save_blocked_users(blocked_users)

        # Update Firebase
        if is_internet_available():
            try:
                db.collection("users").document(card_number).update({"blocked": True})
            except google.api_core.exceptions.DeadlineExceeded:
                logging.warning(f"Firestore transaction timeout ....")
            return jsonify({"status": "success", "message": f"User {card_number} has been blocked."})
    except Exception as e:
        return jsonify({"status": "error", "message": f"Error blocking user: {str(e)}"}), 500


#  Unblock User API
@app.route("/unblock_user", methods=["GET"])
@require_api_key
def unblock_user():
    try:
        card_number = request.args.get("card_number")
        blocked_users = load_blocked_users()
        if card_number in blocked_users:
            del blocked_users[card_number]
            save_blocked_users(blocked_users)

            # Update Firebase
            if is_internet_available():
                try:
                    db.collection("users").document(card_number).update({"blocked": False})
                except google.api_core.exceptions.DeadlineExceeded:
                    logging.warning(f"Firestore transaction timeout ....")

                return jsonify({"status": "success", "message": f"User {card_number} has been unblocked."})
        else:
            return jsonify({"status": "error", "message": "User is not blocked."}), 404
    except Exception as e:
        return jsonify({"status": "error", "message": f"Error unblocking user: {str(e)}"}), 500


#  Relay Control via Firebase
def check_relay_status():
    """Monitor relay control from Firebase."""
    if db is None:
        return
    try:
        doc = db.collection("relay_control").document("status").get()
        if doc.exists:
            action = doc.to_dict().get("action", "normal")
            relay = doc.to_dict().get("relay", "normal")
            
            if relay == "RELAY_1":
                relay = RELAY_1
            elif relay == "RELAY_2":
                relay = RELAY_2
            else:
                logging.warning(f"Invalid relay identifier: {relay}")
                return
                
            operate_relay(action, relay)
    except google.api_core.exceptions.DeadlineExceeded:
        logging.warning("Firestore transaction timeout during relay status check")
    except Exception as e:
        logging.error(f"Error fetching relay status from Firebase: {str(e)}")


#  Load Local User Data
def load_local_users():
    try:
        with open(USER_DATA_FILE, "r") as file:
            return json.load(file)
    except FileNotFoundError:
        return {}


#  Save Local User Data
def save_local_users(users):
    with open(USER_DATA_FILE, "w") as file:
        json.dump(users, file, indent=4)


def cache_transaction(transaction):
    """Stores transactions locally when internet is unavailable."""
    transactions = []
    if os.path.exists(TRANSACTION_CACHE_FILE):
        with open(TRANSACTION_CACHE_FILE, "r") as file:
            transactions = json.load(file)

    transactions.append(transaction)

    with open(TRANSACTION_CACHE_FILE, "w") as file:
        json.dump(transactions, file, indent=4)


def sync_transactions():
    """Syncs offline transactions with Firebase when internet is restored."""
    if not os.path.exists(TRANSACTION_CACHE_FILE):
        return

    if is_internet_available() and db is not None:
        try:
            with open(TRANSACTION_CACHE_FILE, "r") as file:
                transactions = json.load(file)

            if not transactions:
                return

            batch_size = 10
            index = 0
            synced_count = 0
            
            while index < len(transactions):
                batch = transactions[index:index + batch_size]
                for txn in batch:
                    try:
                        db.collection("transactions").add(txn)
                        synced_count += 1
                    except google.api_core.exceptions.DeadlineExceeded:
                        logging.warning("Firestore transaction timeout during sync")
                    except Exception as e:
                        logging.error(f"Error syncing transaction: {str(e)}")
                index += batch_size
                time.sleep(1)  # Rate limiting

            if synced_count > 0:
                os.remove(TRANSACTION_CACHE_FILE)  # Clear the cache after sync
                logging.info(f"Offline transactions synced successfully: {synced_count} transactions")

        except Exception as e:
            logging.error(f"Error syncing transactions: {str(e)}")


def sync_users_from_firebase():
    """Listens for real-time Firebase updates and stores users locally in users.json."""
    if db is None:
        logging.debug("Firebase not initialized, skipping user sync.")
        return
        
    if is_internet_available():
        try:
            users_ref = db.collection("users")

            # ✅ Real-time listener for Firebase updates
            def on_snapshot(col_snapshot, changes, read_time):
                """Triggered when users are added/modified in Firebase."""
                try:
                    users = load_local_users()  # Load existing users

                    for change in changes:
                        doc = change.document.to_dict()

                        # ✅ Prevent crashes if card_number is missing
                        if "card_number" not in doc:
                            logging.warning(f"Skipping document {change.document.id}: Missing 'card_number'.")
                            continue  # Ignore this document

                        card_number = doc["card_number"]

                        if change.type.name == "ADDED" or change.type.name == "MODIFIED":
                            users[card_number] = doc  # Add or update user
                            logging.info(f"User {doc.get('name', 'Unknown')} (Card: {card_number}) added/updated.")

                        elif change.type.name == "REMOVED":
                            users.pop(card_number, None)  # Remove user if deleted
                            logging.info(f"User with Card {card_number} removed.")

                    save_local_users(users)  # ✅ Save changes to users.json
                except Exception as e:
                    logging.error(f"Error in Firebase user snapshot callback: {str(e)}")

            # ✅ Attach Firestore real-time listener
            if users_ref:
                users_ref.on_snapshot(on_snapshot)

            logging.info("Listening for real-time Firebase user updates...")

        except google.api_core.exceptions.DeadlineExceeded:
            logging.warning("Firestore transaction timeout during user sync setup")
        except Exception as e:
            logging.error(f"Error setting up real-time Firebase sync: {str(e)}")


def sync_blocked_users_from_firebase():
    """Listens for real-time Firebase updates and updates local blocked users list."""
    if db is None:
        logging.debug("Firebase not initialized, skipping blocked user sync.")
        return

    try:
        blocked_users_ref = db.collection("users")

        def on_snapshot(col_snapshot, changes, read_time):
            """Triggered when users are blocked/unblocked in Firebase."""
            try:
                blocked_users = load_blocked_users()  # Load existing blocked users

                for change in changes:
                    doc = change.document.to_dict()

                    if "blocked" in doc:
                        card_number = change.document.id  # Use Firebase document ID as card number

                        if doc["blocked"]:
                            blocked_users[card_number] = True
                            logging.info(f"User {card_number} blocked via Firebase.")
                        else:
                            blocked_users.pop(card_number, None)
                            logging.info(f"User {card_number} unblocked via Firebase.")

                save_blocked_users(blocked_users)  # ✅ Save changes locally
            except Exception as e:
                logging.error(f"Error in Firebase snapshot callback: {str(e)}")

        #  Attach Firestore real-time listener
        if blocked_users_ref:
            blocked_users_ref.on_snapshot(on_snapshot)

        logging.info("Listening for real-time Firebase blocked user updates...")

    except google.api_core.exceptions.DeadlineExceeded:
        logging.warning("Firestore transaction timeout during blocked user sync")
    except Exception as e:
        logging.error(f"Error setting up Firebase blocked user sync: {str(e)}")

rate_limiter = ScanRateLimiter(delay_seconds=5)
#  Handle Access Control (Now Accepts Only One Argument)
def handle_access(bits, value, reader_id):
    try:
        global relay_status
        if bits == 26:
            card_number = str(int(f"{value:026b}"[1:25], 2))
            if not rate_limiter.should_process(card_number):
                logging.info(f"Duplicate scan ignored: {epc}")
                return  # Skip processing this duplicate
            print(f"Scanned Card from Reader {reader_id}: {card_number}")
            timestamp = int(time.time())

            # Fetch user data from Firebase
            #             user_ref = db.collection("users").document(card_number).get()
            #             user_data = user_ref.to_dict() if user_ref.exists else None
            

            # Determine which relay to operate
            relay = RELAY_1 if reader_id == 1 else RELAY_2

            if card_number in blocked_users:
                print(f"Access Denied: {card_number} is BLOCKED")
                transaction = {"card_number": card_number, "name": "Blocked User", "status": "Blocked",
                               "timestamp": timestamp, "reader": reader_id}
            elif card_number in users:
                user = users[card_number]
                print(f"Access Granted: {user['name']} from Reader {reader_id}")
                transaction = {"card_number": card_number, "name": user["name"], "status": "Access Granted",
                               "timestamp": timestamp, "reader": reader_id}
                if relay_status == 0:
                    operate_relay("normal_rfid", relay)
            else:
                print("Access Denied: Unknown Card")
                transaction = {"card_number": card_number, "name": "Unknown", "status": "Access Denied",
                               "timestamp": timestamp, "reader": reader_id}

            # Store transaction in Firebase
#             if is_internet_available():
            try:
#                     db.collection("transactions").add(transaction)
                transaction_queue.put(transaction)
            #                 db.collection("transactions").document(timestamp).set(transaction)
            except google.api_core.exceptions.DeadlineExceeded:
                logging.warning(f"Firestore transaction timeout for card {card_number}")
            except Exception as e:
                logging.error(f"Firebase error for card {card_number}: {str(e)}")

#             else:
#                 cache_transaction(transaction)

            # Send transaction data to webpage in real-time
            recent_transactions.append(transaction)
            if len(recent_transactions) > 10:
                recent_transactions.pop(0)
        else:
            logging.warning(f"Invalid Wiegand bits received: {bits} from reader {reader_id}")

    except ValueError as e:
        logging.error(f"Value error in handle_access for reader {reader_id}: {str(e)}")
    except KeyError as e:
        logging.error(f"Key error in handle_access for reader {reader_id}: {str(e)}")
    except Exception as e:
        logging.error(f"Unexpected error in handle_access for reader {reader_id}: {str(e)}")

def transaction_uploader():
    while True:
        transaction = transaction_queue.get()
        if is_internet_available():
            try:
                db.collection("transactions").add(transaction)
                logging.info(f"Transaction uploaded: {transaction}")
            except Exception as e:
                logging.error(f"Error uploading transaction: {str(e)}")
                cache_transaction(transaction)
        else:
            logging.warning("No internet. Transaction cached.")
            cache_transaction(transaction)
        transaction_queue.task_done()

#  Relay Control
def operate_relay(action, relay):
    global relay_status
    try:
        # Check if GPIO is available
        if not hasattr(GPIO, 'output'):
            logging.warning("GPIO not available. Relay operation skipped.")
            return
            
        if action == "open_hold":
            GPIO.output(relay, GPIO.LOW)
            relay_status = 1
            logging.info(f"Relay {relay} opened (hold)")
        elif action == "close_hold":
            GPIO.output(relay, GPIO.HIGH)
            relay_status = 2
            logging.info(f"Relay {relay} closed (hold)")
        elif action == "normal":
            relay_status = 0
            logging.info(f"Relay {relay} set to normal mode")
        elif action == "normal_rfid":
            relay_status = 0
            GPIO.output(relay, GPIO.LOW)
            time.sleep(1)
            GPIO.output(relay, GPIO.HIGH)
            logging.info(f"Relay {relay} pulsed (normal RFID)")
        else:
            logging.warning(f"Invalid relay action received: {action}")

    except Exception as e:
        logging.error(f"Error setting relay {relay}: {str(e)}")
        # Don't crash, just log the error


def check_user_status():
    """Monitor user control from Firebase."""
    if db is None:
        return
    try:
        doc = db.collection("user_control").document("status").get()
        if doc.exists:
            action = doc.to_dict().get("action", "normal")
            if action == "normal":
                logging.debug("User status: normal")
            elif action == "updated":
                try:
                    sync_users_from_firebase()
                    db.collection("user_control").document("status").update({"action": "normal"})
                    logging.info("User data updated from Firebase")
                except Exception as e:
                    logging.error(f"Error updating user data: {str(e)}")
            else:
                logging.warning(f"Invalid user update action: {action}")

    except google.api_core.exceptions.DeadlineExceeded:
        logging.warning("Firestore transaction timeout during user status check")
    except Exception as e:
        logging.error(f"Error checking user status: {str(e)}")


#  Background Thread to Sync Transactions and Check Relay Control
def sync_loop():
    while True:
        try:
            #         watchdog.kick()
            if is_internet_available():
                try:
                    sync_blocked_users_from_firebase()
                    logging.debug('Firebase sync completed')
                    check_relay_status()
                    #             sync_users_from_firebase()
                    check_user_status()
                    logging.debug('User status check completed')
                    sync_transactions()
                except Exception as e:
                    logging.error(f"Error in Firebase sync operations: {str(e)}")
            else:
                logging.debug("No internet connection. Skipping Firebase sync.")
                
            sync_interval = int(os.environ.get('SYNC_INTERVAL', 60))
            time.sleep(sync_interval)  # Check every 60 seconds

        except Exception as e:
            logging.error(f"Error in sync loop: {str(e)}")
            time.sleep(5)  # Wait 5 seconds before retrying


#  Start Wiegand Readers with error handling
recent_transactions = []
wiegand1 = None
wiegand2 = None

# watchdog = WatchdogTimer(timeout=90)
# watchdog.start()

if pi is not None:
    try:
        print("Readers initialised successfully")
        print(pi)
        wiegand1 = WiegandDecoder(pi, D0_PIN_1, D1_PIN_1, lambda b, v: handle_access(b, v, 1))
        wiegand2 = WiegandDecoder(pi, D0_PIN_2, D1_PIN_2, lambda b, v: handle_access(b, v, 2))
        users = load_local_users()
        blocked_users = load_blocked_users()
        print("Readers initialised successfully")
        logging.info("RFID readers initialized successfully.")
    except Exception as e:
        logging.error(f"Error initializing RFID readers: {str(e)}")
        wiegand1 = None
        wiegand2 = None
else:
    logging.warning("Pigpio not available. RFID readers will be disabled.")

threading.Thread(target=sync_loop, daemon=True).start()
threading.Thread(target=transaction_uploader, daemon=True).start()

def cleanup():
    """Cleanup function for graceful shutdown"""
    logging.info("Starting cleanup...")
    try:
        # Cleanup Wiegand readers
        if wiegand1 is not None:
            try:
                wiegand1.cancel()
                logging.info("Wiegand reader 1 stopped")
            except Exception as e:
                logging.error(f"Error stopping wiegand1: {str(e)}")
                
        if wiegand2 is not None:
            try:
                wiegand2.cancel()
                logging.info("Wiegand reader 2 stopped")
            except Exception as e:
                logging.error(f"Error stopping wiegand2: {str(e)}")
        
        # Cleanup pigpio
        if pi is not None:
            try:
                pi.stop()
                logging.info("Pigpio stopped")
            except Exception as e:
                logging.error(f"Error stopping pigpio: {str(e)}")
        
        # Cleanup GPIO
        try:
            GPIO.cleanup()
            logging.info("GPIO cleanup completed")
        except Exception as e:
            logging.error(f"Error during GPIO cleanup: {str(e)}")
            
    except Exception as e:
        logging.error(f"Error during cleanup: {str(e)}")

try:
    print("Waiting for RFID card scans...")
    flask_host = os.environ.get('FLASK_HOST', '0.0.0.0')
    flask_port = int(os.environ.get('FLASK_PORT', 5001))
    flask_debug = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    app.run(host=flask_host, port=flask_port, debug=flask_debug)
except KeyboardInterrupt:
    print("\nStopping Wiegand readers...")
    cleanup()
except Exception as e:
    logging.error(f"Unexpected error: {str(e)}")
    cleanup()
finally:
    cleanup()
