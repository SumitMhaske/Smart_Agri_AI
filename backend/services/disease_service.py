import numpy as np
from PIL import Image
import io

def preprocess_image(image_bytes):
    # Load image from bytes
    img = Image.open(io.BytesIO(image_bytes))
    
    # 1. Resize to match MobileNetV2 input
    img = img.resize((224, 224))
    
    # 2. Convert to array and Normalize (scale 0-1)
    img_array = np.array(img) / 255.0
    
    # 3. Add batch dimension (Expected by TensorFlow: [1, 224, 224, 3])
    img_array = np.expand_dims(img_array, axis=0)
    
    return img_array
