# 원격 제어 가이드 / Remote Control Guide

다른 컴퓨터에서 SO-ARM-101을 제어하는 방법입니다.
How to control SO-ARM-101 from another computer.

## 방법 1: rosbridge + roslibpy (권장) / Method 1: rosbridge + roslibpy (Recommended)

**장점 / Advantages**:
- ROS 표준 프로토콜 사용 / Uses ROS standard protocol
- Python만 있으면 됨 (roslibpy) / Only Python required (roslibpy)
- 웹 브라우저 지원 (roslibjs) / Web browser support (roslibjs)
- 크로스 플랫폼 / Cross-platform

### 구성 / Architecture

```
┌──────────────────────────────────────────────────────────────┐
│ 컴퓨터 A (로봇 연결, ROS2 있음) / Computer A (Robot, ROS2)     │
│ IP: 192.168.1.100                                             │
│                                                               │
│  ┌─────────────────────────────────────────────┐             │
│  │ ros2 launch so-arm-101_bridge rosbridge.launch.py        │
│  │                                              │             │
│  │  • rosbridge_websocket (ws://0.0.0.0:9090)  │             │
│  │  • hardware_bridge_node                      │             │
│  └─────────────────────────────────────────────┘             │
└─────────────────────┬────────────────────────────────────────┘
                      │
                      │ WebSocket (JSON over TCP)
                      │
┌─────────────────────┴────────────────────────────────────────┐
│ 컴퓨터 B (ROS 없음, Python만 있음)                             │
│ Computer B (No ROS, Python only)                              │
│ IP: 192.168.1.200                                             │
│                                                               │
│  ┌─────────────────────────────────────────────┐             │
│  │ python roslib_publisher.py                  │             │
│  │   --host 192.168.1.100                      │             │
│  │   --port 9090                               │             │
│  └─────────────────────────────────────────────┘             │
└──────────────────────────────────────────────────────────────┘
```

### 설정 방법 / Setup

#### 1단계: 컴퓨터 A (로봇 서버) 설정 / Step 1: Computer A (Robot Server)

**rosbridge 설치 / Install rosbridge** (한 번만 / once):
```bash
sudo apt install ros-humble-rosbridge-server
```

**서비스 시작 / Start services**:
```bash
ros2 launch so-arm-101_bridge rosbridge.launch.py
```

**방화벽 설정 / Firewall** (필요시 / if needed):
```bash
sudo ufw allow 9090
```

#### 2단계: 컴퓨터 B (클라이언트) 설정 / Step 2: Computer B (Client)

**roslibpy 설치 / Install roslibpy** (한 번만 / once):
```bash
pip install roslibpy
```

**Interactive 모드 / Interactive mode**:
```bash
python roslib_publisher.py --host 192.168.1.100 --mode interactive
```

**Python 코드 / Python code**:
```python
from so_arm_bridge.roslib_client import SO101RoslibClient

# 원격 서버에 연결 / Connect to remote server
with SO101RoslibClient(host='192.168.1.100', port=9090) as client:
    # 로봇 제어 / Control robot
    client.publish_joint_command({
        'shoulder_pan': 30,
        'shoulder_lift': 20
    }, use_degrees=True)

    # 궤적 실행 / Execute trajectory
    trajectory = [
        {'positions': {'shoulder_pan': 0}, 'time_from_start': 0.0},
        {'positions': {'shoulder_pan': 45}, 'time_from_start': 2.0},
        {'positions': {'shoulder_pan': 0}, 'time_from_start': 4.0},
    ]
    client.publish_joint_trajectory(trajectory, use_degrees=True)
```

---

## 방법 2: 웹 브라우저에서 제어 / Method 2: Web Browser Control

rosbridge는 JavaScript에서도 사용할 수 있습니다 (roslibjs).
rosbridge can also be used from JavaScript (roslibjs).

### HTML + JavaScript 예제 / Example

```html
<!DOCTYPE html>
<html>
<head>
    <title>SO-ARM-101 Web Control</title>
    <script src="https://cdn.jsdelivr.net/npm/roslib@1/build/roslib.min.js"></script>
</head>
<body>
    <h1>SO-ARM-101 Control</h1>
    <button onclick="moveShoulderPan(30)">Shoulder Pan +30°</button>
    <button onclick="moveHome()">Home</button>

    <script>
        var ros = new ROSLIB.Ros({
            url: 'ws://192.168.1.100:9090'
        });

        ros.on('connection', function() {
            console.log('Connected to rosbridge');
        });

        var jointPub = new ROSLIB.Topic({
            ros: ros,
            name: '/joint_states/command',
            messageType: 'sensor_msgs/JointState'
        });

        function moveShoulderPan(degrees) {
            var msg = new ROSLIB.Message({
                header: { stamp: { sec: 0, nanosec: 0 }, frame_id: '' },
                name: ['shoulder_pan'],
                position: [degrees * Math.PI / 180],  // Convert to radians
                velocity: [],
                effort: []
            });
            jointPub.publish(msg);
        }

        function moveHome() {
            var msg = new ROSLIB.Message({
                header: { stamp: { sec: 0, nanosec: 0 }, frame_id: '' },
                name: ['shoulder_pan', 'shoulder_lift', 'elbow_flex',
                       'wrist_flex', 'wrist_roll', 'gripper'],
                position: [0, 0, 0, 0, 0, 0],
                velocity: [],
                effort: []
            });
            jointPub.publish(msg);
        }
    </script>
</body>
</html>
```

---

## 방법 3: HTTP REST API / Method 3: HTTP REST API

웹 프레임워크로 REST API를 추가할 수 있습니다.
You can add a REST API using a web framework.

### Flask 서버 예제 / Flask Server Example

```python
from flask import Flask, request, jsonify
from so_arm_bridge.roslib_client import SO101RoslibClient

app = Flask(__name__)

# Global client (keep connection alive)
client = SO101RoslibClient(host='localhost', port=9090)
client.connect()

@app.route('/joint_command', methods=['POST'])
def joint_command():
    data = request.json
    positions = data.get('positions', {})
    use_degrees = data.get('use_degrees', True)

    client.publish_joint_command(positions, use_degrees=use_degrees)
    return jsonify({'status': 'success'})

@app.route('/home', methods=['POST'])
def home():
    client.move_to_home()
    return jsonify({'status': 'success'})

@app.route('/trajectory', methods=['POST'])
def trajectory():
    data = request.json
    client.publish_joint_trajectory(
        data.get('trajectory', []),
        use_degrees=data.get('use_degrees', True)
    )
    return jsonify({'status': 'success'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
```

**사용 / Usage**:
```bash
curl -X POST http://192.168.1.100:8080/joint_command \
  -H "Content-Type: application/json" \
  -d '{"positions": {"shoulder_pan": 30, "shoulder_lift": 20}}'
```

---

## 네트워크 테스트 / Network Testing

### 연결 확인 / Check Connection

**서버 (컴퓨터 A) / Server**:
```bash
# rosbridge가 리스닝 중인지 확인 / Check rosbridge is listening
netstat -tulpn | grep 9090
ss -tulpn | grep 9090
```

**클라이언트 (컴퓨터 B) / Client**:
```bash
# 서버 접속 가능한지 확인 / Check server is reachable
nc -zv 192.168.1.100 9090
```

### 방화벽 설정 / Firewall Configuration

**Ubuntu**:
```bash
sudo ufw allow 9090
```

**Windows**:
```powershell
New-NetFirewallRule -DisplayName "rosbridge" -Direction Inbound -LocalPort 9090 -Protocol TCP -Action Allow
```

---

## 문제 해결 / Troubleshooting

### "Connection refused"
- rosbridge_server가 실행 중인지 확인 / Check rosbridge_server is running
- 방화벽 설정 확인 / Check firewall
- IP 주소가 올바른지 확인 / Check IP address

### "WebSocket connection failed"
- rosbridge_server 재시작 / Restart rosbridge_server
- 포트 충돌 확인 / Check port conflict

### 느린 응답 / Slow Response
- 네트워크 지연 확인 / Check network latency: `ping 192.168.1.100`
- WiFi → Ethernet으로 변경 / Switch to Ethernet

---

## 성능 / Performance

| 네트워크 / Network | 예상 지연 / Expected Latency | 적합성 / Suitability |
|-------------------|------------------------------|----------------------|
| 로컬 / Local | < 1ms | Excellent |
| Ethernet | 1-5ms | Excellent |
| WiFi | 5-20ms | Good |
| VPN | 10-100ms | Moderate |
| 인터넷 / Internet | 50-500ms | Limited |

---

## 예제 시나리오 / Example Scenarios

### 시나리오 1: 랩탑에서 원격 제어 / Remote Laptop Control

```bash
# 데스크탑 (192.168.1.100): 로봇 연결
ros2 launch so-arm-101_bridge rosbridge.launch.py

# 랩탑 (WiFi): 제어 / Laptop control
python roslib_publisher.py --host 192.168.1.100 --mode interactive
>>> set shoulder_pan 30
>>> home
```

### 시나리오 2: Jupyter Notebook

```python
# Cell 1: Connect
from so_arm_bridge.roslib_client import SO101RoslibClient
client = SO101RoslibClient(host='192.168.1.100', port=9090)
client.connect()

# Cell 2: Control
client.publish_joint_command({'shoulder_pan': 45}, use_degrees=True)

# Cell 3: Read state
client.subscribe_joint_states(callback=lambda s: print(s))

# Cell 4: Cleanup
client.disconnect()
```

---

## Legacy: ZeroMQ 방식 (구 버전) / Legacy: ZeroMQ Method (Old)

> **참고**: ZMQ 방식은 rosbridge로 대체되었습니다.
> **Note**: ZMQ method is deprecated in favor of rosbridge.

이전 ZMQ 기반 코드는 여전히 사용 가능하지만, 새 프로젝트에서는 rosbridge + roslibpy를 권장합니다.

이전 파일들 / Legacy files:
- `zmq_relay_node.py` - ZMQ to ROS2 relay (deprecated)
- `scripts/conda_publisher.py` - ZMQ publisher (deprecated)

---

## 요약 / Summary

✅ **권장 방법 / Recommended**: rosbridge + roslibpy
- ROS 표준 프로토콜 / ROS standard protocol
- Python, JavaScript 지원 / Python, JavaScript support
- 웹 브라우저 지원 / Web browser support

```bash
# 서버 / Server
ros2 launch so-arm-101_bridge rosbridge.launch.py

# 클라이언트 / Client
pip install roslibpy
python roslib_publisher.py --host SERVER_IP
```
