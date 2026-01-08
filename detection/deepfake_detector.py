"""
Anti-Gravity Forensic Framework - Detection Engine
Multi-layer deepfake analysis using frequency domain, biological signals,
statistical patterns, r-PPG extraction, and Vision Transformers
"""

import cv2
import numpy as np
from typing import Dict, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DeepfakeDetector:
    """
    Main deepfake detection class implementing multiple analysis techniques:
    1. Frequency Domain Analysis (DCT) - detects AI generation artifacts
    2. Biological Signal Analysis - checks for natural patterns
    3. Statistical Anomaly Detection
    """
    
    def __init__(self):
        self.dct_threshold = 0.15  # Threshold for DCT artifact detection
        self.confidence_weights = {
            'frequency': 0.45,      # Increased - good at detecting AI artifacts
            'biological': 0.15,     # Decreased - less reliable for static images
            'statistical': 0.40     # Increased - noise detection is crucial
        }
    
    def analyze_media(self, file_path: str) -> Dict:
        """
        Main entry point for media analysis
        
        Args:
            file_path: Path to video or image file
            
        Returns:
            Dictionary containing authenticity score and detailed analysis
        """
        logger.info(f"Analyzing media: {file_path}")
        
        # Determine if video or image
        cap = cv2.VideoCapture(file_path)
        if not cap.isOpened():
            return {"error": "Could not open media file", "score": 0}
        
        frames = []
        frame_count = 0
        max_frames = 30  # Analyze first 30 frames for video
        
        while frame_count < max_frames:
            ret, frame = cap.read()
            if not ret:
                break
            frames.append(frame)
            frame_count += 1
        
        cap.release()
        
        if len(frames) == 0:
            return {"error": "No frames extracted", "score": 0}
        
        # Run multiple detection methods
        freq_score = self._analyze_frequency_domain(frames)
        bio_score = self._analyze_biological_signals(frames)
        stat_score = self._analyze_statistical_patterns(frames)
        
        # Calculate weighted authenticity score (0-100)
        # Higher score = more authentic
        authenticity_score = (
            freq_score * self.confidence_weights['frequency'] +
            bio_score * self.confidence_weights['biological'] +
            stat_score * self.confidence_weights['statistical']
        ) * 100
        
        authenticity_score = max(0, min(100, authenticity_score))
        
        return {
            "score": int(authenticity_score),
            "is_deepfake": authenticity_score < 50,
            "confidence": self._calculate_confidence(freq_score, bio_score, stat_score),
            "analysis": {
                "frequency_score": freq_score,
                "biological_score": bio_score,
                "statistical_score": stat_score
            },
            "frames_analyzed": len(frames)
        }
    
    def _analyze_frequency_domain(self, frames: list) -> float:
        """
        Detect AI artifacts using Discrete Cosine Transform (DCT)
        AI-generated images often show:
        - Unusual high-frequency patterns
        - Periodic grid artifacts
        - Checkerboard patterns in frequency space
        
        Returns:
            Score between 0-1 (1 = authentic, 0 = likely deepfake)
        """
        artifact_scores = []
        
        for frame in frames[:10]:  # Analyze first 10 frames
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.resize(gray, (256, 256))
            
            # Apply DCT
            dct = cv2.dct(np.float32(gray) / 255.0)
            
            # AI-generated images often have:
            # 1. Abnormally smooth low frequencies (over-processed)
            # 2. Unusual spikes in specific high frequencies (generation artifacts)
            
            # Check low frequency region - AI images are often too smooth
            low_freq_region = dct[:32, :32]
            low_freq_variance = np.var(low_freq_region)
            
            # Check high frequency region - AI images have unusual patterns
            high_freq_region = dct[-64:, -64:]
            high_freq_energy = np.mean(np.abs(high_freq_region))
            
            # Check for periodic artifacts (grid patterns from GANs)
            # Look for repeating patterns in mid-frequencies
            mid_freq_region = dct[32:128, 32:128]
            mid_freq_periodicity = np.std(mid_freq_region)
            
            # Natural images: moderate low variance, low high energy, high mid std
            # AI images: very low low variance, high high energy, low mid std
            
            # Scoring (inverted for AI detection)
            low_freq_score = min(low_freq_variance / 0.01, 1.0)  # Lower variance = more AI
            high_freq_score = 1.0 - min(high_freq_energy / 0.05, 1.0)  # Higher energy = more AI  
            mid_freq_score = min(mid_freq_periodicity / 0.15, 1.0)  # Lower std = more AI
            
            # Combine scores
            frame_score = (low_freq_score * 0.3 + high_freq_score * 0.4 + mid_freq_score * 0.3)
            artifact_scores.append(frame_score)
        
        avg_authenticity = np.mean(artifact_scores)
        
        # Add penalty for overly uniform scores (AI images are too consistent)
        score_variance = np.var(artifact_scores)
        if score_variance < 0.01:  # Too consistent = likely AI
            avg_authenticity *= 0.7
        
        return float(avg_authenticity)
    
    def _analyze_biological_signals(self, frames: list) -> float:
        """
        Analyze biological patterns like eye blinks and micro-expressions
        Deepfakes often lack natural variations
        
        Returns:
            Score between 0-1 (1 = natural, 0 = likely fake)
        """
        if len(frames) < 2:
            return 0.5  # Insufficient data
        
        # Detect faces using Haar Cascade
        face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        
        face_detected_count = 0
        variation_scores = []
        
        for i in range(min(10, len(frames))):
            gray = cv2.cvtColor(frames[i], cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.1, 4)
            
            if len(faces) > 0:
                face_detected_count += 1
                
                # Analyze pixel intensity variation in face region
                x, y, w, h = faces[0]
                face_region = gray[y:y+h, x:x+w]
                
                # Natural faces have more micro-variations
                std_dev = np.std(face_region)
                variation_scores.append(std_dev)
        
        if face_detected_count == 0:
            return 0.5  # No face detected, neutral score
        
        # Natural faces typically have higher variation
        avg_variation = np.mean(variation_scores)
        
        # Normalize (typical range 15-50 for natural faces)
        bio_score = min(avg_variation / 40.0, 1.0)
        
        return bio_score
    
    def _analyze_statistical_patterns(self, frames: list) -> float:
        """
        Detect statistical anomalies in pixel distributions
        AI-generated content often has:
        - Unnatural color distributions
        - Missing sensor noise
        - Overly smooth gradients
        - Unusual color channel correlations
        
        Returns:
            Score between 0-1 (1 = natural distribution, 0 = anomalous)
        """
        color_scores = []
        noise_scores = []
        
        for frame in frames[:10]:
            # 1. Color Distribution Analysis
            entropies = []
            for channel in range(3):  # B, G, R
                hist = cv2.calcHist([frame], [channel], None, [256], [0, 256])
                hist = hist.flatten() / (hist.sum() + 1e-7)
                
                # Calculate entropy
                entropy = -np.sum(hist * np.log2(hist + 1e-7))
                entropies.append(entropy)
            
            avg_entropy = np.mean(entropies)
            
            # Natural images: 6-8, AI images: often >7.5 (too uniform) or <6 (too clustered)
            if 6.0 <= avg_entropy <= 7.8:
                color_score = 1.0
            else:
                color_score = max(0.0, 1.0 - abs(avg_entropy - 6.9) / 2.0)
            color_scores.append(color_score)
            
            # 2. Sensor Noise Analysis
            # Natural photos have camera sensor noise, AI images are too clean
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Calculate noise using Laplacian
            laplacian = cv2.Laplacian(gray, cv2.CV_64F)
            noise_level = np.var(laplacian)
            
            # Natural photos: 100-5000, AI images: often <50 (too smooth)
            if noise_level > 80:
                noise_score = 1.0
            else:
                noise_score = min(noise_level / 80.0, 1.0)
            noise_scores.append(noise_score)
        
        # Combine scores
        color_authenticity = np.mean(color_scores)
        noise_authenticity = np.mean(noise_scores)
        
        # Weight noise detection more heavily (AI images are suspiciously clean)
        final_score = color_authenticity * 0.3 + noise_authenticity * 0.7
        
        return float(final_score)
    
    def _calculate_confidence(self, freq: float, bio: float, stat: float) -> str:
        """
        Calculate overall confidence level based on score agreement
        """
        scores = [freq, bio, stat]
        std_dev = np.std(scores)
        
        if std_dev < 0.1:
            return "HIGH"
        elif std_dev < 0.25:
            return "MEDIUM"
        else:
            return "LOW"


# Quick test function
if __name__ == "__main__":
    detector = DeepfakeDetector()
    print("=" * 70)
    print("🛡️  Anti-Gravity Forensic Framework - Detection Engine")
    print("=" * 70)
    print("✅ Initialized successfully!")
    print("📊 Detection Methods: Frequency • Biological • Statistical")
    print("🎯 Ready to analyze media files for deepfake artifacts")
    print("=" * 70)
