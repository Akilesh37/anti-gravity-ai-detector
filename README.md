# Anti-Gravity: Automated Deepfake Forensic & Control Framework

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

> AI-driven security platform that identifies deepfakes, establishes decentralized chain-of-custody, and executes automated commands across platforms to combat digital misinformation

## 🚀 Features

- **Multi-Layer Detection**: Frequency domain analysis, biological signal detection, statistical pattern recognition
- **Blockchain Verification**: Immutable storage on Polygon network
- **Real-time Analysis**: Get authenticity scores in seconds
- **Beautiful UI**: Premium dark theme with smooth animations
- **REST API**: Easy integration with other applications

## 🛠️ Technology Stack

### Backend
- Python 3.10+
- OpenCV for video/image processing
- Flask for REST API
- NumPy for numerical analysis

### Blockchain
- Solidity ^0.8.20
- Hardhat development framework
- OpenZeppelin contracts
- Polygon (testnet/mainnet)

### Frontend
- Vanilla HTML/CSS/JavaScript
- Modern glassmorphism design
- Responsive layout

## 📦 Installation

### 1. Clone the repository
```bash
cd /Users/akileshsenthilkumar/Desktop/projects/anti-gravity
```

### 2. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 3. Install Node.js dependencies (for smart contracts)
```bash
npm install
```

### 4. Set up environment variables
```bash
cp .env.example .env
# Edit .env with your configuration
```

## 🎯 Quick Start

### Run the API Server
```bash
cd api
python api_server.py
```

The API will be available at `http://localhost:5000`

### Open the Frontend
```bash
cd frontend
# Open index.html in your browser or use a simple HTTP server:
python -m http.server 8080
```

Navigate to `http://localhost:8080`

### Compile Smart Contracts
```bash
npx hardhat compile
```

### Deploy to Testnet
```bash
npx hardhat run scripts/deploy.js --network polygonMumbai
```

## 📡 API Endpoints

### Health Check
```
GET /health
```

### Analyze Media
```
POST /api/analyze
Content-Type: multipart/form-data
Body: file (video or image)

Response:
{
  "success": true,
  "data": {
    "score": 87,
    "is_deepfake": false,
    "confidence": "HIGH",
    "analysis": {...},
    "content_hash": "abc123..."
  }
}
```

### Quick Check
```
POST /api/quick-check
(Same as analyze but faster, less accurate)
```

## 🧪 Testing

### Test the detector
```bash
python detection/deepfake_detector.py
```

### Test smart contracts
```bash
npx hardhat test
```

## 📊 How It Works

1. **Upload**: User uploads video/image
2. **Analysis**: AI detects deepfakes using:
   - DCT frequency analysis
   - Biological signal patterns
   - Statistical anomalies
3. **Scoring**: System generates 0-100 authenticity score
4. **Blockchain**: Result stored on-chain (optional)
5. **Verification**: Anyone can verify the hash

## 🔐 Smart Contract Functions

```solidity
// Register media with authenticity score
registerMedia(ipfsHash, score, confidence)

// Verify if media is authentic
verifyMedia(ipfsHash) → (isAuthentic, score)

// Check if likely deepfake
isDeepfake(ipfsHash) → bool
```

## 🎨 Features Roadmap

- [x] Basic deepfake detection
- [x] Smart contract registry
- [x] Web interface
- [ ] IPFS integration
- [ ] Blockchain minting
- [ ] Proof of Origin (camera-to-blockchain)
- [ ] Fact-checker incentive system

## 📝 License

MIT License - feel free to use for your projects!

## 🤝 Contributing

Contributions welcome! Please open an issue or submit a pull request.

## ⚠️ Disclaimer

This tool provides probability-based detection and should not be considered 100% accurate. Always verify important content through multiple sources.

---

Built with ❤️ using AI + Blockchain
