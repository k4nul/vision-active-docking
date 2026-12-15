# Detections of one camera frame for the four-fan demo path.
std_msgs/Header header
uint32 sequence
# Frame time in seconds on the monotonic clock shared with the decision node.
float64 stamp_s
BlobGeometry[] blobs
TagGeometry[] tags
