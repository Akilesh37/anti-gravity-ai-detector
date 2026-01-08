"""
Anti-Gravity: Automated Deepfake Forensic & Control Framework - API Server
Provides REST endpoints for forensic analysis, blockchain notarization, 
IPFS storage, and automated command execution across platforms
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import sys
import hashlib
import tempfile
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Add detection module to path
sys.path.append(str(Path(__file__).parent.parent / 'detection'))

from deepfake_detector import DeepfakeDetector
from ipfs_service import get_ipfs_service
from blockchain_service import get_blockchain_service

app = Flask(__name__)
CORS(app)

# Initialize services
detector = DeepfakeDetector()
ipfs_service = None
blockchain_service = None

# Try to initialize IPFS and blockchain services
try:
    ipfs_service = get_ipfs_service()
    logger.info("✅ IPFS service initialized")
except Exception as e:
    logger.warning(f"⚠️  IPFS service unavailable: {e}")

try:
    blockchain_service = get_blockchain_service()
    logger.info("✅ Blockchain service initialized")
except Exception as e:
    logger.warning(f"⚠️  Blockchain service unavailable: {e}")

# Configuration
UPLOAD_FOLDER = tempfile.gettempdir()
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'jpg', 'jpeg', 'png', 'webp', 'gif'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def calculate_hash(file_path):
    """Calculate SHA-256 hash of file"""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'Anti-Gravity Forensic Framework API',
        'version': '2.0.0',
        'capabilities': ['deepfake_detection', 'blockchain_notarization', 'ipfs_storage', 'automation']
    })


@app.route('/api/analyze', methods=['POST'])
def analyze_media():
    """
    Analyze uploaded media for deepfake detection with full forensic pipeline
    
    Expected: multipart/form-data with 'file' field
    Optional: 'mint_nft' (boolean) - whether to mint NFT (default: false)
    Optional: 'recipient' (address) - NFT recipient (default: deployer address)
    
    Returns: JSON with authenticity score, IPFS CIDs, and optional NFT info
    """
    import logging
    logger = logging.getLogger(__name__)
    
    # Check if file is present
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'Empty filename'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'File type not allowed'}), 400
    
    # Get options
    mint_nft = request.form.get('mint_nft', 'false').lower() == 'true'
    recipient = request.form.get('recipient', None)
    
    filename = None
    
    try:
        # Save file temporarily
        filename = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(filename)
        
        logger.info(f"📝 Analyzing {file.filename}...")
        
        # Calculate content hash
        content_hash = calculate_hash(filename)
        logger.info(f"🔐 SHA-256: {content_hash[:16]}...")
        
        # Run deepfake detection
        logger.info("🔍 Running deepfake detection...")
        result = detector.analyze_media(filename)
        
        # Convert numpy types to native Python types for JSON serialization
        if 'score' in result:
            result['score'] = int(result['score'])
        if 'is_deepfake' in result:
            result['is_deepfake'] = bool(result['is_deepfake'])
        if 'frames_analyzed' in result:
            result['frames_analyzed'] = int(result['frames_analyzed'])
        if 'analysis' in result:
            for key in result['analysis']:
                if hasattr(result['analysis'][key], 'item'):
                    result['analysis'][key] = float(result['analysis'][key'])
        
        # Add hash and filename to result
        result['content_hash'] = content_hash
        result['original_filename'] = file.filename
        
        # Upload to IPFS if available
        ipfs_data = {}
        if ipfs_service:
            try:
                logger.info("📤 Uploading to IPFS...")
                media_cid, metadata_cid = ipfs_service.upload_media_with_metadata(
                    file_path=filename,
                    sha256_hash=content_hash,
                    authenticity_score=result['score'],
                    analysis=result['analysis'],
                    confidence=result['confidence']
                )
                
                if media_cid and metadata_cid:
                    ipfs_data = {
                        'media_cid': media_cid,
                        'metadata_cid': metadata_cid,
                        'media_url': ipfs_service.get_gateway_url(media_cid),
                        'metadata_url': ipfs_service.get_gateway_url(metadata_cid)
                    }
                    result['ipfs'] = ipfs_data
                    logger.info(f"✅ Uploaded to IPFS: {media_cid}")
                else:
                    logger.warning("⚠️  IPFS upload incomplete")
                    
            except Exception as e:
                logger.error(f"❌ IPFS upload failed: {e}")
                result['ipfs_error'] = str(e)
        
        # Mint NFT if requested and blockchain service available
        if mint_nft and blockchain_service and ipfs_data.get('metadata_cid'):
            try:
                logger.info("🎨 Minting authenticity NFT...")
                
                # Use provided recipient or deployer address
                nft_recipient = recipient if recipient else blockchain_service.account.address
                
                tx_result = blockchain_service.mint_nft(
                    recipient=nft_recipient,
                    ipfs_hash=ipfs_data['media_cid'],
                    metadata_uri=ipfs_data['metadata_cid'],
                    authenticity_score=result['score'],
                    confidence=result['confidence']
                )
                
                if tx_result:
                    result['nft'] = {
                        'token_id': tx_result['token_id'],
                        'transaction_hash': tx_result['transaction_hash'],
                        'block_number': tx_result['block_number'],
                        'recipient': nft_recipient,
                        'explorer_url': f"https://mumbai.polygonscan.com/tx/{tx_result['transaction_hash']}"
                    }
                    logger.info(f"✅ NFT minted! Token ID: {tx_result['token_id']}")
                else:
                    logger.warning("⚠️  NFT minting failed")
                    result['nft_error'] = "Minting failed"
                    
            except Exception as e:
                logger.error(f"❌ NFT minting error: {e}")
                result['nft_error'] = str(e)
        
        # Clean up temporary file
        if os.path.exists(filename):
            os.remove(filename)
        
        logger.info(f"✅ Analysis complete for {file.filename}")
        
        return jsonify({
            'success': True,
            'data': result
        })
    
    except Exception as e:
        # Clean up on error
        if filename and os.path.exists(filename):
            os.remove(filename)
        
        logger.error(f"❌ Analysis failed: {e}")
        
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/quick-check', methods=['POST'])
def quick_check():
    """
    Quick verification check - analyzes first few frames only
    Faster but less accurate than full analysis
    """
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'File type not allowed'}), 400
    
    try:
        filename = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(filename)
        
        # Quick analysis (fewer frames)
        result = detector.analyze_media(filename)
        
        os.remove(filename)
        
        return jsonify({
            'success': True,
            'data': {
                'score': result['score'],
                'is_deepfake': result['is_deepfake'],
                'confidence': result['confidence']
            }
        })
    
    except Exception as e:
        if os.path.exists(filename):
            os.remove(filename)
        return jsonify({'error': str(e)}), 500


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get API statistics"""
    return jsonify({
        'detector_config': {
            'dct_threshold': detector.dct_threshold,
            'confidence_weights': detector.confidence_weights
        },
        'allowed_formats': list(ALLOWED_EXTENSIONS),
        'max_file_size_mb': 100
    })


@app.route('/api/verify/<ipfs_hash>', methods=['GET'])
def verify_ipfs_hash(ipfs_hash):
    """Verify if IPFS hash has been authenticated on blockchain"""
    if not blockchain_service:
        return jsonify({'error': 'Blockchain service unavailable'}), 503
    
    try:
        exists, token_id = blockchain_service.check_if_verified(ipfs_hash)
        
        if exists:
            verification_data = blockchain_service.verify_nft(token_id)
            return jsonify({
                'success': True,
                'verified': True,
                'token_id': token_id,
                'data': verification_data
            })
        else:
            return jsonify({
                'success': True,
                'verified': False,
                'message': 'Media not found on blockchain'
            })
    except Exception as e:
        logger.error(f"❌ Verification failed: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/nft/<int:token_id>', methods=['GET'])
def get_nft_info(token_id):
    """Get NFT authenticity token information"""
    if not blockchain_service:
        return jsonify({'error': 'Blockchain service unavailable'}), 503
    
    try:
        verification_data = blockchain_service.verify_nft(token_id)
        if verification_data:
            return jsonify({
                'success': True,
                'token_id': token_id,
                'data': verification_data
            })
        else:
            return jsonify({'success': False, 'error': 'NFT not found'}), 404
    except Exception as e:
        logger.error(f"❌ Failed to get NFT info: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/ipfs/<cid>', methods=['GET'])
def get_ipfs_info(cid):
    """Get IPFS file information and gateway URLs"""
    if not ipfs_service:
        return jsonify({'error': 'IPFS service unavailable'}), 503
    
    try:
        return jsonify({
            'success': True,
            'cid': cid,
            'gateway_url': ipfs_service.get_gateway_url(cid),
            'pinata_url': f"https://gateway.pinata.cloud/ipfs/{cid}",
            'ipfs_io_url': f"https://ipfs.io/ipfs/{cid}"
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/services/status', methods=['GET'])
def get_services_status():
    """Get status of all integrated services"""
    status = {
        'detector': True,
        'ipfs': ipfs_service is not None,
        'blockchain': blockchain_service is not None
    }
    
    if blockchain_service:
        try:
            balance = blockchain_service.get_balance()
            status['blockchain_details'] = {
                'connected': blockchain_service.w3.is_connected(),
                'account': blockchain_service.account.address if blockchain_service.account else None,
                'balance_matic': float(balance) if balance else None,
                'chain_id': blockchain_service.w3.eth.chain_id if blockchain_service.w3 else None
            }
        except:
            pass
    
    if ipfs_service:
        status['ipfs_details'] = {
            'using_pinata': ipfs_service.use_pinata,
            'configured': True
        }
    
    return jsonify(status)


if __name__ == '__main__':
    port = int(os.getenv('FLASK_PORT', 5000))
    debug = os.getenv('FLASK_ENV', 'development') == 'development'
    
    print("=" * 70)
    print("🚀 Anti-Gravity Forensic Framework API Server Starting...")
    print(f"📍 Port: {port}")
    print(f"🔧 Debug Mode: {debug}")
    print("🎯 Capabilities: Forensic Analysis • Blockchain • IPFS • Automation")
    print("=" * 70)
    
    app.run(debug=debug, port=port, host='0.0.0.0')
