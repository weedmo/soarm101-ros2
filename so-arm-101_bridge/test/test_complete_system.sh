#!/bin/bash
# Complete System Integration Test
# Tests the full pipeline: Conda Publisher → ZMQ → ROS2

set -e

echo "╔═══════════════════════════════════════════════════╗"
echo "║   SO-ARM-101 Complete System Test                ║"
echo "║   Testing: Conda → ZMQ → ROS2 Pipeline           ║"
echo "╚═══════════════════════════════════════════════════╝"
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

PASSED=0
FAILED=0

# Test results
TEST_RESULTS=()

function test_result() {
    local name="$1"
    local status="$2"

    if [ "$status" == "PASS" ]; then
        echo -e "${GREEN}✓${NC} $name"
        ((PASSED++))
        TEST_RESULTS+=("✓ $name")
    else
        echo -e "${RED}✗${NC} $name"
        ((FAILED++))
        TEST_RESULTS+=("✗ $name")
    fi
}

# Test 1: Check if pyzmq is available
echo "Test 1: Checking Python dependencies..."
if python3 -c "import zmq" 2>/dev/null; then
    test_result "Python ZeroMQ module available" "PASS"
    HAS_ZMQ=1
else
    test_result "Python ZeroMQ module available" "FAIL"
    HAS_ZMQ=0
    echo -e "${YELLOW}Note: Install with: pip install pyzmq or apt install python3-zmq${NC}"
fi
echo ""

# Test 2: Check if ROS2 is sourced
echo "Test 2: Checking ROS2 environment..."
if [ -n "$ROS_DISTRO" ]; then
    test_result "ROS2 environment sourced ($ROS_DISTRO)" "PASS"
    HAS_ROS=1
else
    test_result "ROS2 environment sourced" "FAIL"
    HAS_ROS=0
    echo -e "${YELLOW}Note: Source ROS2 with: source /opt/ros/jazzy/setup.bash${NC}"
fi
echo ""

# Test 3: Check if package is built
echo "Test 3: Checking package installation..."
if [ -f "$HOME/.local/bin/python_bridge_node" ]; then
    test_result "Python bridge node installed" "PASS"
else
    test_result "Python bridge node installed" "FAIL"
    echo -e "${YELLOW}Note: Install with: cd so-arm-101_bridge && python3 setup.py develop --user${NC}"
fi
echo ""

# Test 4: Standalone Conda Publisher Test
echo "Test 4: Testing Conda Publisher (standalone)..."
if [ "$HAS_ZMQ" == "1" ]; then
    cd /home/weed/soarm/src/so-arm-101_bridge
    if timeout 10 python3 test/test_conda_publisher.py --test 1 > /tmp/conda_test.log 2>&1; then
        if grep -q "All tests passed" /tmp/conda_test.log || grep -q "Connection test passed" /tmp/conda_test.log; then
            test_result "Conda Publisher connection test" "PASS"
        else
            test_result "Conda Publisher connection test" "FAIL"
            echo "Log: $(tail -5 /tmp/conda_test.log)"
        fi
    else
        test_result "Conda Publisher connection test" "FAIL"
        echo "Log: $(tail -5 /tmp/conda_test.log)"
    fi
else
    test_result "Conda Publisher connection test" "SKIP (no ZMQ)"
fi
echo ""

# Test 5: Python Bridge Node Startup
echo "Test 5: Testing Python Bridge Node startup..."
if [ "$HAS_ROS" == "1" ]; then
    export PATH=$PATH:~/.local/bin
    if timeout 3 python_bridge_node > /tmp/bridge_test.log 2>&1; then
        # Timeout is expected
        if grep -q "SO-101 Python Bridge started" /tmp/bridge_test.log; then
            test_result "Python Bridge Node startup" "PASS"
        else
            test_result "Python Bridge Node startup" "FAIL"
            echo "Log: $(cat /tmp/bridge_test.log)"
        fi
    else
        # Check if it started successfully before timeout
        if grep -q "SO-101 Python Bridge started" /tmp/bridge_test.log; then
            test_result "Python Bridge Node startup" "PASS"
        else
            test_result "Python Bridge Node startup" "FAIL"
            echo "Log: $(cat /tmp/bridge_test.log)"
        fi
    fi
else
    test_result "Python Bridge Node startup" "SKIP (no ROS2)"
fi
echo ""

# Test 6: Check C++ Bridge Node
echo "Test 6: Testing C++ Bridge Node..."
if [ "$HAS_ROS" == "1" ]; then
    cd /home/weed/soarm
    if [ -f "install/so-arm-101_bridge/lib/so-arm-101_bridge/so101_bridge_node" ]; then
        test_result "C++ Bridge Node installed" "PASS"
    else
        test_result "C++ Bridge Node installed" "FAIL"
    fi
else
    test_result "C++ Bridge Node installed" "SKIP (no ROS2)"
fi
echo ""

# Summary
echo "╔═══════════════════════════════════════════════════╗"
echo "║   TEST SUMMARY                                    ║"
echo "╚═══════════════════════════════════════════════════╝"
echo ""

for result in "${TEST_RESULTS[@]}"; do
    echo "$result"
done

echo ""
echo "Results: ${GREEN}$PASSED passed${NC}, ${RED}$FAILED failed${NC}"
echo ""

if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}🎉 All tests passed!${NC}"
    echo ""
    echo "Next steps:"
    echo "1. Start full system: ros2 launch so-arm-101_bridge bridge.launch.py"
    echo "2. Control from Conda: python conda_publisher.py --mode interactive"
    exit 0
else
    echo -e "${RED}⚠️  Some tests failed${NC}"
    echo ""
    echo "Please fix the failures and run again."
    exit 1
fi
