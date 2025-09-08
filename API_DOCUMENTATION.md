# RFID Access Control System - API Documentation

## Overview
The RFID Access Control System provides RESTful APIs for configuration and management of users, relays, and system operations.

## Authentication
Most APIs require authentication using an API key. You can provide the API key in two ways:
1. **URL Parameter**: `?api_key=YOUR_API_KEY`
2. **HTTP Header**: `X-API-Key: YOUR_API_KEY`

## Base URL
```
http://your-raspberry-pi:5001
```

## API Endpoints

### 1. Home Page
- **URL**: `/`
- **Method**: `GET`
- **Authentication**: Not required
- **Description**: Returns the main web interface
- **Example**: `GET http://192.168.1.100:5001/`

### 2. Add User
- **URL**: `/add_user`
- **Method**: `GET`
- **Authentication**: Required
- **Parameters**:
  - `card_number` (required): Numeric card number
  - `id` (required): User ID
  - `name` (required): User's full name
  - `ref_id` (optional): Reference ID
  - `api_key` (required): API key for authentication
- **Description**: Adds a new user to the system
- **Example**:
  ```bash
  curl "http://192.168.1.100:5001/add_user?api_key=YOUR_API_KEY&card_number=123456789&id=EMP001&name=John%20Smith"
  ```
- **Response**:
  ```json
  {
    "status": "success",
    "message": "User added successfully!"
  }
  ```

### 3. Delete User
- **URL**: `/delete_user`
- **Method**: `GET`
- **Authentication**: Required
- **Parameters**:
  - `card_number` (required): Card number to delete
  - `api_key` (required): API key for authentication
- **Description**: Removes a user from the system
- **Example**:
  ```bash
  curl "http://192.168.1.100:5001/delete_user?api_key=YOUR_API_KEY&card_number=123456789"
  ```
- **Response**:
  ```json
  {
    "status": "success",
    "message": "User deleted successfully!"
  }
  ```

### 4. Search User
- **URL**: `/search_user`
- **Method**: `GET`
- **Authentication**: Not required
- **Parameters**:
  - `id` (required): User ID to search for
- **Description**: Searches for users by ID
- **Example**:
  ```bash
  curl "http://192.168.1.100:5001/search_user?id=EMP001"
  ```
- **Response**:
  ```json
  {
    "status": "success",
    "users": [
      {
        "id": "EMP001",
        "name": "John Smith",
        "card_number": "123456789",
        "ref_id": ""
      }
    ]
  }
  ```

### 5. Block User
- **URL**: `/block_user`
- **Method**: `GET`
- **Authentication**: Required
- **Parameters**:
  - `card_number` (required): Card number to block
  - `api_key` (required): API key for authentication
- **Description**: Blocks a user from accessing the system
- **Example**:
  ```bash
  curl "http://192.168.1.100:5001/block_user?api_key=YOUR_API_KEY&card_number=123456789"
  ```
- **Response**:
  ```json
  {
    "status": "success",
    "message": "User 123456789 has been blocked."
  }
  ```

### 6. Unblock User
- **URL**: `/unblock_user`
- **Method**: `GET`
- **Authentication**: Required
- **Parameters**:
  - `card_number` (required): Card number to unblock
  - `api_key` (required): API key for authentication
- **Description**: Unblocks a previously blocked user
- **Example**:
  ```bash
  curl "http://192.168.1.100:5001/unblock_user?api_key=YOUR_API_KEY&card_number=123456789"
  ```
- **Response**:
  ```json
  {
    "status": "success",
    "message": "User 123456789 has been unblocked."
  }
  ```

### 7. Relay Control
- **URL**: `/relay`
- **Method**: `GET`
- **Authentication**: Required
- **Parameters**:
  - `action` (required): Relay action (`open_hold`, `close_hold`, `normal_rfid`)
  - `relay` (required): Relay number (`1` or `2`)
  - `api_key` (required): API key for authentication
- **Description**: Controls relay operations for door access
- **Actions**:
  - `open_hold`: Keeps relay open (door unlocked)
  - `close_hold`: Keeps relay closed (door locked)
  - `normal_rfid`: Brief pulse for normal door opening
- **Example**:
  ```bash
  curl "http://192.168.1.100:5001/relay?api_key=YOUR_API_KEY&action=open_hold&relay=1"
  ```
- **Response**:
  ```json
  {
    "status": "success",
    "message": "Relay action 'open_hold' executed!"
  }
  ```

### 8. Get Transactions
- **URL**: `/get_transactions`
- **Method**: `GET`
- **Authentication**: Not required
- **Description**: Retrieves the latest 10 RFID access transactions
- **Example**:
  ```bash
  curl "http://192.168.1.100:5001/get_transactions"
  ```
- **Response**:
  ```json
  [
    {
      "card_number": "123456789",
      "name": "John Smith",
      "status": "Access Granted",
      "timestamp": 1640995200,
      "reader": 1
    },
    {
      "card_number": "987654321",
      "name": "Unknown",
      "status": "Access Denied",
      "timestamp": 1640995100,
      "reader": 2
    }
  ]
  ```

## Error Responses

### 400 Bad Request
```json
{
  "status": "error",
  "message": "Missing required parameters: card_number, id, name"
}
```

### 401 Unauthorized
```json
{
  "status": "error",
  "message": "Invalid API key"
}
```

### 404 Not Found
```json
{
  "status": "error",
  "message": "User not found."
}
```

### 500 Internal Server Error
```json
{
  "status": "error",
  "message": "Error: [specific error message]"
}
```

## Usage Examples

### Complete User Management Workflow

1. **Add a new user**:
   ```bash
   curl "http://192.168.1.100:5001/add_user?api_key=YOUR_API_KEY&card_number=123456789&id=EMP001&name=John%20Smith"
   ```

2. **Search for the user**:
   ```bash
   curl "http://192.168.1.100:5001/search_user?id=EMP001"
   ```

3. **Block the user**:
   ```bash
   curl "http://192.168.1.100:5001/block_user?api_key=YOUR_API_KEY&card_number=123456789"
   ```

4. **Unblock the user**:
   ```bash
   curl "http://192.168.1.100:5001/unblock_user?api_key=YOUR_API_KEY&card_number=123456789"
   ```

5. **Delete the user**:
   ```bash
   curl "http://192.168.1.100:5001/delete_user?api_key=YOUR_API_KEY&card_number=123456789"
   ```

### Relay Control Examples

1. **Open door 1**:
   ```bash
   curl "http://192.168.1.100:5001/relay?api_key=YOUR_API_KEY&action=open_hold&relay=1"
   ```

2. **Close door 1**:
   ```bash
   curl "http://192.168.1.100:5001/relay?api_key=YOUR_API_KEY&action=close_hold&relay=1"
   ```

3. **Normal RFID pulse for door 2**:
   ```bash
   curl "http://192.168.1.100:5001/relay?api_key=YOUR_API_KEY&action=normal_rfid&relay=2"
   ```

## Security Notes

- Always use HTTPS in production environments
- Keep your API key secure and don't share it
- Rotate API keys periodically
- Monitor API usage for suspicious activity
- Use strong, unique API keys for each deployment
