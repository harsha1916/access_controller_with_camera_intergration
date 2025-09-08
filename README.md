# RFID Access Control System

A comprehensive RFID-based access control system built with Python Flask, designed for Raspberry Pi deployment with Firebase integration for cloud data synchronization.

## Features

- **Dual RFID Reader Support**: Handles two Wiegand protocol RFID readers simultaneously
- **Real-time Access Control**: Instant door control with relay management
- **Cloud Integration**: Firebase Firestore for real-time data synchronization
- **Offline Operation**: Local JSON storage for offline functionality
- **Web Interface**: Modern, responsive web dashboard for system management
- **User Authentication**: Role-based access control with multiple user levels
- **API Security**: API key authentication for secure operations
- **Comprehensive Logging**: Detailed transaction and system logs
- **24/7 Operation**: Multiple deployment options for continuous operation

## 🚀 Deployment Options

### Option 1: Systemd Service (Recommended for Production)

The most professional way to run your RFID system as a system service that starts automatically on boot.

```bash
# Make installation script executable
chmod +x install_service.sh

# Run the installation script
sudo ./install_service.sh
```

**Features:**
- ✅ Automatic startup on boot
- ✅ Automatic restart on crashes
- ✅ System logging with journalctl
- ✅ Service management commands
- ✅ Security hardening

**Service Management:**
```bash
# Start/Stop/Restart
sudo systemctl start rfid-access-control
sudo systemctl stop rfid-access-control
sudo systemctl restart rfid-access-control

# Check status
sudo systemctl status rfid-access-control

# View logs
sudo journalctl -u rfid-access-control -f
```

### Option 2: Custom Raspberry Pi OS Image

Create a custom Raspberry Pi OS image with the RFID system pre-installed and configured.

```bash
# Make image builder executable
chmod +x build_custom_image.sh

# Build custom image (requires root)
sudo ./build_custom_image.sh
```

**Features:**
- ✅ Pre-installed and configured system
- ✅ Automatic first-boot setup
- ✅ WiFi configuration included
- ✅ SSH enabled by default
- ✅ Ready-to-flash SD card image

**Usage:**
1. Flash the generated image to an SD card
2. Insert into Raspberry Pi
3. Power on - system starts automatically
4. Access web interface at `http://[PI_IP]:5001`

### Option 3: Docker Deployment

Containerized deployment for easy management and updates.

```bash
# Build and run with Docker Compose
docker-compose up -d

# Or build and run manually
docker build -t rfid-access-control .
docker run -d --name rfid-access-control \
  --restart unless-stopped \
  -p 5001:5001 \
  --device=/dev/gpiomem \
  -v $(pwd)/data:/home/easypark \
  rfid-access-control
```

**Features:**
- ✅ Easy updates and rollbacks
- ✅ Isolated environment
- ✅ Health checks
- ✅ Volume persistence
- ✅ Optional reverse proxy

## Environment Configuration

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Environment Variables**:
   - Copy `.env.example` to `.env`
   - Update the following variables:
     - `API_KEY`: Your secure API key for authentication
     - `SECRET_KEY`: Flask secret key for session management
     - `BASE_DIR`: Base directory for file storage
     - `FIREBASE_CRED_FILE`: Path to Firebase credentials JSON file
     - GPIO pin configurations for your hardware setup

3. **Firebase Setup**:
   - Create a Firebase project
   - Download service account credentials as `service.json`
   - Place in the configured `BASE_DIR`

## Web Interface

The system includes a modern web interface accessible at `http://your-raspberry-pi:5001/`

### Authentication System

The web interface includes a secure authentication system with role-based access control:

#### Default Users
- **Admin**: `admin` / `admin123` - Full system access
- **Operator**: `operator` / `operator123` - Can view, add, and block users, control relays
- **Viewer**: `viewer` / `viewer123` - Read-only access to view transactions and search users

#### User Roles
- **Administrator**: Full access to all features including user deletion
- **Operator**: Can manage users (add, block) and control relays
- **Viewer**: Read-only access to view transactions and search users

#### Security Features
- Session persistence using localStorage
- Role-based permission system
- Secure logout functionality
- API key management within the interface

### Interface Features
- **Dashboard**: System status, API configuration, and quick relay control
- **User Management**: Search, add, block, and delete users
- **Transactions**: View recent RFID access transactions
- **Relay Control**: Manual door control with safety confirmations

## API Documentation

For detailed API documentation, see [API_DOCUMENTATION.md](API_DOCUMENTATION.md)

### Quick API Reference

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/` | GET | No | Web interface |
| `/add_user` | GET | Yes | Add new user |
| `/delete_user` | GET | Yes | Delete user |
| `/search_user` | GET | No | Search users |
| `/block_user` | GET | Yes | Block user |
| `/unblock_user` | GET | Yes | Unblock user |
| `/relay` | GET | Yes | Control relays |
| `/get_transactions` | GET | No | Get recent transactions |

## Installation

### Quick Start (Systemd Service)

```bash
# Clone the repository
git clone <repository-url>
cd uhf_rfid_ip

# Install as system service
sudo ./install_service.sh
```

### Manual Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd uhf_rfid_ip
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

4. **Run the application**:
   ```bash
   python ip_based_access.py
   ```

## Hardware Requirements

- Raspberry Pi (3 or 4 recommended)
- 2x Wiegand RFID readers
- 2x Relay modules for door control
- Power supply and wiring components

## GPIO Configuration

The system uses the following GPIO pins (configurable in `.env`):

- **Reader 1**: D0=18, D1=23
- **Reader 2**: D0=19, D1=24
- **Relays**: Relay1=25, Relay2=26

## Monitoring and Maintenance

### System Monitoring

```bash
# Check service status
sudo systemctl status rfid-access-control

# View real-time logs
sudo journalctl -u rfid-access-control -f

# Check system resources
htop
df -h
```

### Backup and Recovery

```bash
# Backup data directory
tar -czf rfid-backup-$(date +%Y%m%d).tar.gz /home/pi/uhf_rfid_ip/data/

# Restore from backup
tar -xzf rfid-backup-YYYYMMDD.tar.gz -C /
```

### Updates

```bash
# Update the system
cd /home/pi/uhf_rfid_ip
git pull
sudo systemctl restart rfid-access-control
```

## Security Notes

- Change default passwords in production
- Use strong API keys
- Enable HTTPS in production
- Regularly update dependencies
- Monitor system logs for suspicious activity
- Use firewall rules to restrict access
- Regular backups of configuration and data

## Troubleshooting

### Common Issues

- **Connection Issues**: Check network connectivity and Firebase credentials
- **GPIO Errors**: Verify pin configurations and hardware connections
- **Permission Errors**: Ensure proper user roles and API key configuration
- **Service Won't Start**: Check logs with `journalctl -u rfid-access-control`
- **Web Interface Not Accessible**: Verify firewall settings and port 5001

### Debug Mode

```bash
# Run in debug mode
FLASK_DEBUG=True python ip_based_access.py

# Check GPIO status
sudo pigpiod
pigs hwver
```

## License

This project is licensed under the MIT License - see the LICENSE file for details.
