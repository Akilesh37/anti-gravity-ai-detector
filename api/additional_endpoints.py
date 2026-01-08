"""
Anti-Gravity Forensic Framework - Additional API Endpoints
Provides verification, NFT query, and blockchain interaction endpoints
"""

# Add these endpoints after the stats endpoint, before if __name__ == '__main__':

# Additional imports at the top
from flask import jsonify
import logging

logger = logging.getLogger(__name__)

@app.route('/api/verify/<ipfs_hash>', methods=['GET'])
def verify_ipfs_hash(ipfs_hash):
    """
    Verify if IPFS hash has been authenticated on blockchain
    
    Args:
        ipfs_hash: IPFS CID to verify
        
    Returns:
        Verification status and NFT details if exists
    """
    if not blockchain_service:
        return jsonify({'error': 'Blockchain service unavailable'}), 503
    
    try:
        exists, token_id = blockchain_service.check_if_verified(ipfs_hash)
        
        if exists:
            # Get verification data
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
    """
    Get NFT authenticity token information
    
    Args:
        token_id: NFT token ID
        
    Returns:
        Complete verification data for the NFT
    """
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
            return jsonify({
                'success': False,
                'error': 'NFT not found'
            }), 404
            
    except Exception as e:
        logger.error(f"❌ Failed to get NFT info: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/ipfs/<cid>', methods=['GET'])
def get_ipfs_info(cid):
    """
    Get IPFS file information and gateway URL
    
    Args:
        cid: IPFS Content Identifier
        
    Returns:
        Gateway URLs for accessing the content
    """
    if not ipfs_service:
        return jsonify({'error': 'IPFS service unavailable'}), 503
    
    try:
        gateway_url = ipfs_service.get_gateway_url(cid)
        
        return jsonify({
            'success': True,
            'cid': cid,
            'gateway_url': gateway_url,
            'pinata_url': f\"https://gateway.pinata.cloud/ipfs/{cid}\",
            'ipfs_io_url': f\"https://ipfs.io/ipfs/{cid}\"
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/services/status', methods=['GET'])
def get_services_status():
    """Get status of all integrated services"""
    status = {
        'detector': True,  # Always available
        'ipfs': ipfs_service is not None,
        'blockchain': blockchain_service is not None
    }
    
    # Get blockchain details if available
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
    
    # Get IPFS details
    if ipfs_service:
        status['ipfs_details'] = {
            'using_pinata': ipfs_service.use_pinata,
            'configured': True
        }
    
    return jsonify(status)
