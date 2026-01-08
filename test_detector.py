"""
Test script to debug the deepfake detector
"""
import sys
sys.path.insert(0, '/Users/akileshsenthilkumar/Desktop/projects/anti-gravity/detection')

from deepfake_detector import DeepfakeDetector
import cv2
import numpy as np

# Create a simple test image
print("Creating test image...")
test_image = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
cv2.imwrite('/tmp/test_image.jpg', test_image)

# Test the detector
print("Initializing detector...")
detector = DeepfakeDetector()

print("Analyzing test image...")
try:
    result = detector.analyze_media('/tmp/test_image.jpg')
    print("✅ Success!")
    print(f"Result: {result}")
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
