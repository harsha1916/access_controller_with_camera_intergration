# RFID Access Control System - Testing Guide

## Overview

This guide explains how to run comprehensive simulation tests to verify that your RFID Access Control System works correctly in various failure scenarios, including when there's no internet or RFID readers connected.

## Test Suites

### 1. Basic Simulation Tests (`test_simulation.py`)
Tests the core functionality and resilience of the system without requiring manual intervention.

### 2. Hardware Failure Tests (`test_hardware_simulation.py`)
Tests system behavior under various hardware failure scenarios (requires some manual intervention).

### 3. Test Runner (`run_tests.py`)
A convenient script to run both test suites with proper configuration.

## Prerequisites

### System Requirements
- Python 3.7 or higher
- RFID Access Control System running on `http://localhost:5001` (or custom URL)
- Internet connection (for some tests)
- Raspberry Pi (for hardware-specific tests)

### Python Dependencies
```bash
pip install requests
```

### System Setup
1. Ensure your RFID system is running
2. Verify the system is accessible at the target URL
3. Have your API key ready (from `.env` file or command line)

## Quick Start

### Run All Tests
```bash
python run_tests.py
```

### Run Only Basic Tests
```bash
python run_tests.py --basic-only
```

### Run Only Hardware Tests
```bash
python run_tests.py --hardware-only
```

### Custom Configuration
```bash
python run_tests.py --url http://192.168.1.100:5001 --api-key your-api-key
```

## Test Details

### Basic Simulation Tests

#### 1. System Status Test
- **Purpose**: Verifies the system is running and accessible
- **What it tests**: Basic connectivity and status endpoint
- **Expected result**: System responds with component status

#### 2. Web Interface Test
- **Purpose**: Ensures the web interface is accessible
- **What it tests**: Main web page loads correctly
- **Expected result**: HTTP 200 response

#### 3. User Management Offline Test
- **Purpose**: Verifies user management works without internet
- **What it tests**: User search and addition in offline mode
- **Expected result**: Operations succeed using local data

#### 4. Transaction Handling Test
- **Purpose**: Tests transaction retrieval functionality
- **What it tests**: Transaction endpoint responses
- **Expected result**: Transactions retrieved successfully

#### 5. Relay Control Test
- **Purpose**: Verifies relay control API functionality
- **What it tests**: Relay control commands
- **Expected result**: Relay control responds correctly

#### 6. API Authentication Test
- **Purpose**: Ensures API key authentication works
- **What it tests**: Requests without API key are rejected
- **Expected result**: HTTP 401 for unauthorized requests

#### 7. Error Handling Test
- **Purpose**: Tests system error handling
- **What it tests**: Invalid endpoint responses
- **Expected result**: Proper error responses (404, etc.)

#### 8. Concurrent Requests Test
- **Purpose**: Tests system under concurrent load
- **What it tests**: Multiple simultaneous requests
- **Expected result**: System handles concurrent requests

#### 9. Data Persistence Test
- **Purpose**: Verifies data persists across requests
- **What it tests**: User creation and retrieval
- **Expected result**: Data remains consistent

#### 10. System Resilience Test
- **Purpose**: Tests system under stress
- **What it tests**: Rapid sequential requests
- **Expected result**: System remains stable

### Hardware Failure Tests

#### 1. No Internet Connection Test
- **Purpose**: Simulates internet disconnection
- **Manual steps**: Disconnect internet when prompted
- **What it tests**: System functionality without internet
- **Expected result**: System continues operating with local data

#### 2. Pigpio Daemon Failure Test
- **Purpose**: Simulates RFID reader hardware failure
- **Manual steps**: Requires sudo to stop/start pigpiod service
- **What it tests**: System behavior without RFID readers
- **Expected result**: System continues with web interface and user management

#### 3. Firebase Connection Failure Test
- **Purpose**: Simulates Firebase/cloud service failure
- **Manual steps**: Disconnect internet or rename service.json
- **What it tests**: System operation without cloud services
- **Expected result**: System operates with local data storage

#### 4. GPIO/Relay Hardware Failure Test
- **Purpose**: Simulates relay hardware issues
- **What it tests**: Relay control API responses
- **Expected result**: API responds correctly (may log hardware warnings)

#### 5. System Stress Test
- **Purpose**: Tests system under high load
- **What it tests**: Concurrent and rapid requests
- **Expected result**: System maintains stability

## Test Results

### Output Files
- `test_results.json` - Basic simulation test results
- `hardware_test_results.json` - Hardware failure test results

### Result Format
```json
{
  "test": "Test Name",
  "status": "PASS|FAIL|SKIP|INFO",
  "message": "Detailed result message",
  "timestamp": "2024-01-01T12:00:00"
}
```

### Success Criteria
- **Excellent**: 100% test pass rate
- **Good**: 80-99% test pass rate
- **Needs Attention**: Below 80% test pass rate

## Troubleshooting

### Common Issues

#### 1. System Not Running
```
❌ Cannot connect to RFID system: Connection refused
```
**Solution**: Start the RFID system first
```bash
python ip_based_access.py
```

#### 2. Wrong API Key
```
❌ API Authentication: Expected 401, got 200
```
**Solution**: Check your API key in `.env` file or command line

#### 3. Permission Denied (Hardware Tests)
```
❌ Pigpio Failure - Service Control: Error: [Errno 13] Permission denied
```
**Solution**: Run with sudo or ensure proper permissions
```bash
sudo python test_hardware_simulation.py
```

#### 4. Network Issues
```
❌ System Status: Connection error: timeout
```
**Solution**: Check network connectivity and firewall settings

### Test-Specific Issues

#### Basic Tests Failing
1. Check if RFID system is running
2. Verify URL and port configuration
3. Check API key configuration
4. Review system logs for errors

#### Hardware Tests Failing
1. Ensure you're on a Raspberry Pi (for pigpio tests)
2. Check sudo privileges
3. Verify service names and paths
4. Review system logs for hardware errors

## Continuous Integration

### Automated Testing
For CI/CD environments, use the `--skip-hardware` flag:
```bash
python run_tests.py --skip-hardware
```

### GitHub Actions Example
```yaml
name: RFID System Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: 3.9
      - name: Install dependencies
        run: pip install requests
      - name: Run tests
        run: python run_tests.py --skip-hardware
```

## Performance Benchmarks

### Expected Performance
- **Response Time**: < 2 seconds for most requests
- **Concurrent Requests**: 80%+ success rate with 10 concurrent requests
- **Sequential Requests**: 80%+ success rate with 20 rapid requests
- **Memory Usage**: Stable under normal load
- **CPU Usage**: < 50% under stress conditions

### Performance Testing
```bash
# Run stress test only
python test_hardware_simulation.py --url http://localhost:5001
# Then select only the stress test when prompted
```

## Security Testing

### API Security
- All sensitive endpoints require API key
- Invalid API keys are rejected with 401
- No sensitive data exposed in error messages

### Web Interface Security
- Authentication system works correctly
- Role-based access control functions
- Session management is secure

## Maintenance

### Regular Testing Schedule
- **Daily**: Basic functionality tests
- **Weekly**: Hardware failure tests
- **Monthly**: Full system stress tests
- **After Updates**: Complete test suite

### Test Data Management
- Tests create temporary users and data
- Clean up test data periodically
- Monitor system logs for test artifacts

## Support

### Getting Help
1. Check the test results for specific error messages
2. Review the system logs for detailed error information
3. Verify system configuration matches test expectations
4. Consult the main system documentation

### Reporting Issues
When reporting test failures, include:
- Test suite name and version
- Complete error messages
- System configuration
- Test results files
- System logs

## Conclusion

These simulation tests provide comprehensive verification that your RFID Access Control System is robust and resilient. Regular testing ensures the system continues to work correctly under various failure conditions, providing confidence in its reliability for production use.

**Remember**: The goal is not just to pass tests, but to ensure your system can handle real-world failure scenarios gracefully and continue providing essential functionality even when components fail.
