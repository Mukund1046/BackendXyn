#!/usr/bin/env python
"""
Test script to verify audio processing dependencies
"""

print("=" * 60)
print("TESTING AUDIO DEPENDENCIES")
print("=" * 60)

# Test 1: Check soundfile
print("\n1. Testing soundfile...")
try:
    import soundfile as sf
    print("   ✅ soundfile is installed")
    print(f"   Version: {sf.__version__}")
except ImportError as e:
    print(f"   ❌ soundfile NOT installed: {e}")
    print("   → Run: pip install soundfile")

# Test 2: Check librosa
print("\n2. Testing librosa...")
try:
    import librosa
    print("   ✅ librosa is installed")
    print(f"   Version: {librosa.__version__}")
except ImportError as e:
    print(f"   ❌ librosa NOT installed: {e}")
    print("   → Run: pip install librosa")

# Test 3: Check if librosa can use soundfile backend
print("\n3. Testing librosa audio loading...")
try:
    import librosa
    import soundfile
    import numpy as np
    import tempfile
    import os
    
    # Create a test audio file (1 second of silence)
    sample_rate = 22050
    duration = 1
    audio_data = np.zeros(sample_rate * duration, dtype=np.float32)
    
    # Save to temp file
    temp_file = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
    temp_path = temp_file.name
    temp_file.close()
    
    soundfile.write(temp_path, audio_data, sample_rate)
    print(f"   ✅ Created test audio: {temp_path}")
    
    # Try to load with librosa
    y, sr = librosa.load(temp_path, sr=None)
    print(f"   ✅ librosa.load() works!")
    print(f"   Audio shape: {y.shape}, Sample rate: {sr}")
    
    # Cleanup
    os.unlink(temp_path)
    print("   ✅ Audio backend is working correctly!")
    
except Exception as e:
    print(f"   ❌ librosa audio loading FAILED: {e}")
    print("   This is the issue causing NoBackendError!")

# Test 4: Check parselmouth
print("\n4. Testing praat-parselmouth...")
try:
    import parselmouth
    print("   ✅ praat-parselmouth is installed")
except ImportError as e:
    print(f"   ❌ praat-parselmouth NOT installed: {e}")
    print("   → Run: pip install praat-parselmouth")

# Test 5: Check pydub
print("\n5. Testing pydub...")
try:
    import pydub
    print("   ✅ pydub is installed")
except ImportError as e:
    print(f"   ❌ pydub NOT installed: {e}")
    print("   → Run: pip install pydub")

# Test 6: Check ML libraries
print("\n6. Testing ML libraries...")
try:
    import tensorflow as tf
    print(f"   ✅ tensorflow: {tf.__version__}")
except ImportError:
    print("   ❌ tensorflow NOT installed")

try:
    import sklearn
    print(f"   ✅ scikit-learn: {sklearn.__version__}")
except ImportError:
    print("   ❌ scikit-learn NOT installed")

try:
    import xgboost
    print(f"   ✅ xgboost: {xgboost.__version__}")
except ImportError:
    print("   ❌ xgboost NOT installed")

print("\n" + "=" * 60)
print("SUMMARY")
print("=" * 60)

# Final check
try:
    import soundfile
    import librosa
    print("✅ All audio dependencies are installed!")
    print("\nIf you're still getting NoBackendError:")
    print("1. Make sure you restart the backend after installing")
    print("2. Check you're using the same Python environment")
    print("3. Run this test in the same environment as the backend")
except ImportError as e:
    print(f"❌ Missing dependencies: {e}")
    print("\nInstall missing packages:")
    print("pip install soundfile librosa pydub praat-parselmouth")

print("=" * 60)
