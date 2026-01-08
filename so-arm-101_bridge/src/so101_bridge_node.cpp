#include <chrono>
#include <memory>
#include <string>
#include <vector>

#include "rclcpp/rclcpp.hpp"
#include "sensor_msgs/msg/joint_state.hpp"
#include "trajectory_msgs/msg/joint_trajectory.hpp"
#include "urdf/model.h"

using namespace std::chrono_literals;

class SO101BridgeNode : public rclcpp::Node
{
public:
  SO101BridgeNode()
  : Node("so101_bridge_node")
  {
    // Declare parameters
    this->declare_parameter<std::string>("urdf_file", "");
    this->declare_parameter<double>("publish_rate", 50.0);  // Hz

    // Get parameters
    std::string urdf_file = this->get_parameter("urdf_file").as_string();
    double publish_rate = this->get_parameter("publish_rate").as_double();

    // Load URDF and extract joint names
    if (!urdf_file.empty()) {
      if (!loadURDF(urdf_file)) {
        RCLCPP_ERROR(this->get_logger(), "Failed to load URDF file: %s", urdf_file.c_str());
        return;
      }
    } else {
      // Use default joint names if no URDF provided
      joint_names_ = {"shoulder_pan", "shoulder_lift", "elbow_flex",
                      "wrist_flex", "wrist_roll", "gripper"};
    }

    // Initialize joint states
    initializeJointStates();

    // Create publishers
    joint_state_pub_ = this->create_publisher<sensor_msgs::msg::JointState>(
        "/joint_states", 10);

    joint_trajectory_pub_ = this->create_publisher<trajectory_msgs::msg::JointTrajectory>(
        "/joint_trajectory", 10);

    // Create subscribers
    joint_state_cmd_sub_ = this->create_subscription<sensor_msgs::msg::JointState>(
        "/joint_states/command", 10,
        std::bind(&SO101BridgeNode::jointStateCommandCallback, this, std::placeholders::_1));

    joint_trajectory_cmd_sub_ = this->create_subscription<trajectory_msgs::msg::JointTrajectory>(
        "/joint_trajectory/command", 10,
        std::bind(&SO101BridgeNode::jointTrajectoryCommandCallback, this, std::placeholders::_1));

    // Create timer for publishing joint states
    auto timer_period = std::chrono::duration<double>(1.0 / publish_rate);
    timer_ = this->create_wall_timer(
        std::chrono::duration_cast<std::chrono::milliseconds>(timer_period),
        std::bind(&SO101BridgeNode::publishJointStates, this));

    RCLCPP_INFO(this->get_logger(), "SO-101 Bridge Node initialized with %zu joints",
                joint_names_.size());
    RCLCPP_INFO(this->get_logger(), "Publishing at %.1f Hz", publish_rate);
  }

private:
  bool loadURDF(const std::string& urdf_file)
  {
    urdf::Model model;
    if (!model.initFile(urdf_file)) {
      RCLCPP_ERROR(this->get_logger(), "Failed to parse URDF file");
      return false;
    }

    // Extract revolute and prismatic joints
    for (const auto& joint_pair : model.joints_) {
      const auto& joint = joint_pair.second;
      if (joint->type == urdf::Joint::REVOLUTE ||
          joint->type == urdf::Joint::PRISMATIC ||
          joint->type == urdf::Joint::CONTINUOUS) {
        joint_names_.push_back(joint->name);

        // Store joint limits
        if (joint->limits) {
          joint_limits_lower_.push_back(joint->limits->lower);
          joint_limits_upper_.push_back(joint->limits->upper);
        } else {
          joint_limits_lower_.push_back(-3.14159);
          joint_limits_upper_.push_back(3.14159);
        }
      }
    }

    RCLCPP_INFO(this->get_logger(), "Loaded URDF with %zu movable joints", joint_names_.size());
    for (size_t i = 0; i < joint_names_.size(); ++i) {
      RCLCPP_INFO(this->get_logger(), "  Joint %zu: %s [%.3f, %.3f]",
                  i, joint_names_[i].c_str(),
                  joint_limits_lower_[i], joint_limits_upper_[i]);
    }

    return true;
  }

  void initializeJointStates()
  {
    current_positions_.resize(joint_names_.size(), 0.0);
    current_velocities_.resize(joint_names_.size(), 0.0);
    current_efforts_.resize(joint_names_.size(), 0.0);
    target_positions_.resize(joint_names_.size(), 0.0);
  }

  void publishJointStates()
  {
    // Gradually move current positions towards target positions (simple interpolation)
    for (size_t i = 0; i < current_positions_.size(); ++i) {
      double error = target_positions_[i] - current_positions_[i];
      current_positions_[i] += error * 0.1;  // Simple proportional control

      // Clamp to joint limits
      if (!joint_limits_lower_.empty()) {
        current_positions_[i] = std::max(joint_limits_lower_[i],
                                         std::min(joint_limits_upper_[i],
                                                 current_positions_[i]));
      }
    }

    // Publish joint_states
    auto msg = sensor_msgs::msg::JointState();
    msg.header.stamp = this->now();
    msg.name = joint_names_;
    msg.position = current_positions_;
    msg.velocity = current_velocities_;
    msg.effort = current_efforts_;

    joint_state_pub_->publish(msg);
  }

  void jointStateCommandCallback(const sensor_msgs::msg::JointState::SharedPtr msg)
  {
    RCLCPP_DEBUG(this->get_logger(), "Received joint_states/command");

    // Update target positions based on commanded joint states
    for (size_t i = 0; i < msg->name.size(); ++i) {
      auto it = std::find(joint_names_.begin(), joint_names_.end(), msg->name[i]);
      if (it != joint_names_.end()) {
        size_t idx = std::distance(joint_names_.begin(), it);
        if (i < msg->position.size()) {
          target_positions_[idx] = msg->position[i];
        }
      }
    }
  }

  void jointTrajectoryCommandCallback(const trajectory_msgs::msg::JointTrajectory::SharedPtr msg)
  {
    RCLCPP_INFO(this->get_logger(), "Received joint_trajectory/command with %zu points",
                msg->points.size());

    if (msg->points.empty()) {
      RCLCPP_WARN(this->get_logger(), "Received empty trajectory");
      return;
    }

    // Store the trajectory for execution
    current_trajectory_ = *msg;
    trajectory_start_time_ = this->now();
    executing_trajectory_ = true;

    // For now, just set target to the last point in the trajectory
    // A more sophisticated implementation would interpolate through all points
    const auto& last_point = msg->points.back();

    for (size_t i = 0; i < msg->joint_names.size(); ++i) {
      auto it = std::find(joint_names_.begin(), joint_names_.end(), msg->joint_names[i]);
      if (it != joint_names_.end()) {
        size_t idx = std::distance(joint_names_.begin(), it);
        if (i < last_point.positions.size()) {
          target_positions_[idx] = last_point.positions[i];
        }
      }
    }

    // Publish the trajectory for monitoring
    joint_trajectory_pub_->publish(*msg);
  }

  // Publishers
  rclcpp::Publisher<sensor_msgs::msg::JointState>::SharedPtr joint_state_pub_;
  rclcpp::Publisher<trajectory_msgs::msg::JointTrajectory>::SharedPtr joint_trajectory_pub_;

  // Subscribers
  rclcpp::Subscription<sensor_msgs::msg::JointState>::SharedPtr joint_state_cmd_sub_;
  rclcpp::Subscription<trajectory_msgs::msg::JointTrajectory>::SharedPtr joint_trajectory_cmd_sub_;

  // Timer
  rclcpp::TimerBase::SharedPtr timer_;

  // Joint information
  std::vector<std::string> joint_names_;
  std::vector<double> joint_limits_lower_;
  std::vector<double> joint_limits_upper_;

  // Current state
  std::vector<double> current_positions_;
  std::vector<double> current_velocities_;
  std::vector<double> current_efforts_;
  std::vector<double> target_positions_;

  // Trajectory execution
  trajectory_msgs::msg::JointTrajectory current_trajectory_;
  rclcpp::Time trajectory_start_time_;
  bool executing_trajectory_ = false;
};

int main(int argc, char * argv[])
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<SO101BridgeNode>());
  rclcpp::shutdown();
  return 0;
}
