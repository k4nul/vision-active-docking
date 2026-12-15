# Four-fan demo command. header.stamp and frame_s give the frame it answers.
std_msgs/Header header
uint32 sequence
uint8 north
uint8 south
uint8 east
uint8 west
bool force_off
# Demo state (CLEAR, READY, ACCEPT, REJECT, REMOVE, FAULT, ...).
string state
float64 frame_s
# Monotonic time the decision node used as "now" for this frame.
float64 received_s
