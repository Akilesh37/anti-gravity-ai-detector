"""
Anti-Gravity Forensic Framework - IPFS Service
Handles decentralized storage of media files and metadata for immutable chain-of-custody
"""

import ipfshttpclient
import json
import os
import logging
from typing import Dict, Optional, Tuple
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)


class IPFSService:
    """
    IPFS service for decentralized file storage and retrieval
    Supports both local IPFS nodes and Pinata cloud service
    """
    
    def __init__(self, use_pinata: bool = False):
        """
        Initialize IPFS client
        
        Args:
            use_pinata: If True, use Pinata API instead of local IPFS node
        """
        self.use_pinata = use_pinata
        self.client = None
        self.pinata_api_key = os.getenv('PINATA_API_KEY')
        self.pinata_secret_key = os.getenv('PINATA_SECRET_KEY')
        self.pinata_jwt = os.getenv('PINATA_JWT')
        
        if not use_pinata:
            # Connect to local IPFS node
            try:
                ipfs_host = os.getenv('IPFS_HOST', '127.0.0.1')
                ipfs_port = int(os.getenv('IPFS_PORT', 5001))
                self.client = ipfshttpclient.connect(f'/ip4/{ipfs_host}/tcp/{ipfs_port}/http')
                logger.info(f"✅ Connected to local IPFS node at {ipfs_host}:{ipfs_port}")
            except Exception as e:
                logger.warning(f"⚠️  Could not connect to local IPFS: {e}")
                logger.info("💡 Falling back to Pinata service")
                self.use_pinata = True
    
    def upload_file(self, file_path: str, pin: bool = True) -> Optional[str]:
        """
        Upload a file to IPFS
        
        Args:
            file_path: Path to file to upload
            pin: Whether to pin the file for persistence
            
        Returns:
            IPFS CID (Content Identifier) or None if failed
        """
        try:
            if self.use_pinata:
                return self._upload_to_pinata(file_path)
            else:
                result = self.client.add(file_path, pin=pin)
                cid = result['Hash']
                logger.info(f"📤 Uploaded to IPFS: {cid}")
                return cid
        except Exception as e:
            logger.error(f"❌ Failed to upload file to IPFS: {e}")
            return None
    
    def upload_json(self, data: Dict, pin: bool = True) -> Optional[str]:
        """
        Upload JSON metadata to IPFS
        
        Args:
            data: Dictionary to upload as JSON
            pin: Whether to pin the data
            
        Returns:
            IPFS CID or None if failed
        """
        try:
            json_str = json.dumps(data, indent=2)
            
            if self.use_pinata:
                return self._upload_json_to_pinata(data)
            else:
                result = self.client.add_json(data)
                cid = result
                if pin:
                    self.client.pin.add(cid)
                logger.info(f"📤 Uploaded JSON to IPFS: {cid}")
                return cid
        except Exception as e:
            logger.error(f"❌ Failed to upload JSON to IPFS: {e}")
            return None
    
    def get_file(self, cid: str, output_path: Optional[str] = None) -> Optional[bytes]:
        """
        Retrieve a file from IPFS
        
        Args:
            cid: IPFS Content Identifier
            output_path: Optional path to save the file
            
        Returns:
            File content as bytes or None if failed
        """
        try:
            if self.use_pinata:
                import requests
                url = f"https://gateway.pinata.cloud/ipfs/{cid}"
                response = requests.get(url)
                content = response.content
            else:
                content = self.client.cat(cid)
            
            if output_path:
                with open(output_path, 'wb') as f:
                    f.write(content)
                logger.info(f"📥 Retrieved from IPFS and saved to {output_path}")
            
            return content
        except Exception as e:
            logger.error(f"❌ Failed to retrieve from IPFS: {e}")
            return None
    
    def get_json(self, cid: str) -> Optional[Dict]:
        """
        Retrieve JSON data from IPFS
        
        Args:
            cid: IPFS Content Identifier
            
        Returns:
            Parsed JSON dictionary or None if failed
        """
        try:
            if self.use_pinata:
                import requests
                url = f"https://gateway.pinata.cloud/ipfs/{cid}"
                response = requests.get(url)
                return response.json()
            else:
                return self.client.get_json(cid)
        except Exception as e:
            logger.error(f"❌ Failed to retrieve JSON from IPFS: {e}")
            return None
    
    def pin_hash(self, cid: str) -> bool:
        """
        Pin a hash to ensure persistence
        
        Args:
            cid: IPFS Content Identifier to pin
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if self.use_pinata:
                return self._pin_to_pinata(cid)
            else:
                self.client.pin.add(cid)
                logger.info(f"📌 Pinned to IPFS: {cid}")
                return True
        except Exception as e:
            logger.error(f"❌ Failed to pin hash: {e}")
            return False
    
    def get_gateway_url(self, cid: str) -> str:
        """
        Get public gateway URL for a CID
        
        Args:
            cid: IPFS Content Identifier
            
        Returns:
            Public gateway URL
        """
        if self.use_pinata:
            return f"https://gateway.pinata.cloud/ipfs/{cid}"
        else:
            return f"https://ipfs.io/ipfs/{cid}"
    
    def create_metadata_json(
        self,
        media_cid: str,
        sha256_hash: str,
        authenticity_score: int,
        analysis: Dict,
        confidence: str,
        verified_by: str = "Anti-Gravity Forensic Framework",
        original_filename: str = ""
    ) -> Dict:
        """
        Create standardized metadata JSON for blockchain registration
        
        Args:
            media_cid: IPFS CID of the original media file
            sha256_hash: SHA256 hash of the media
            authenticity_score: 0-100 authenticity score
            analysis: Detailed analysis breakdown
            confidence: Confidence level (HIGH/MEDIUM/LOW)
            verified_by: Verifier identifier
            original_filename: Original filename
            
        Returns:
            Metadata dictionary ready for IPFS upload
        """
        metadata = {
            "name": "Anti-Gravity Authenticity Certificate",
            "description": f"Deepfake verification certificate for {original_filename or 'media file'}",
            "image": self.get_gateway_url(media_cid),
            "attributes": [
                {
                    "trait_type": "Authenticity Score",
                    "value": authenticity_score,
                    "display_type": "number"
                },
                {
                    "trait_type": "Confidence Level",
                    "value": confidence
                },
                {
                    "trait_type": "Verification Status",
                    "value": "Authentic" if authenticity_score >= 50 else "Likely Deepfake"
                }
            ],
            "properties": {
                "media_cid": media_cid,
                "sha256_hash": sha256_hash,
                "authenticity_score": authenticity_score,
                "analysis": analysis,
                "confidence": confidence,
                "verified_by": verified_by,
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "framework_version": "2.0.0",
                "original_filename": original_filename
            }
        }
        
        return metadata
    
    def upload_media_with_metadata(
        self,
        file_path: str,
        sha256_hash: str,
        authenticity_score: int,
        analysis: Dict,
        confidence: str
    ) -> Tuple[Optional[str], Optional[str]]:
        """
        Upload media file and its metadata to IPFS
        
        Args:
            file_path: Path to media file
            sha256_hash: SHA256 hash of the media
            authenticity_score: 0-100 authenticity score
            analysis: Detailed analysis breakdown
            confidence: Confidence level
            
        Returns:
            Tuple of (media_cid, metadata_cid) or (None, None) if failed
        """
        try:
            # Upload media file
            logger.info("📤 Uploading media to IPFS...")
            media_cid = self.upload_file(file_path, pin=True)
            
            if not media_cid:
                return None, None
            
            # Create and upload metadata
            logger.info("📤 Creating and uploading metadata...")
            metadata = self.create_metadata_json(
                media_cid=media_cid,
                sha256_hash=sha256_hash,
                authenticity_score=authenticity_score,
                analysis=analysis,
                confidence=confidence,
                original_filename=Path(file_path).name
            )
            
            metadata_cid = self.upload_json(metadata, pin=True)
            
            if not metadata_cid:
                return media_cid, None
            
            logger.info(f"✅ Successfully uploaded to IPFS")
            logger.info(f"   Media CID: {media_cid}")
            logger.info(f"   Metadata CID: {metadata_cid}")
            
            return media_cid, metadata_cid
            
        except Exception as e:
            logger.error(f"❌ Failed to upload media with metadata: {e}")
            return None, None
    
    # Pinata-specific methods
    
    def _upload_to_pinata(self, file_path: str) -> Optional[str]:
        """Upload file to Pinata service"""
        import requests
        
        if not self.pinata_jwt and not (self.pinata_api_key and self.pinata_secret_key):
            logger.error("❌ Pinata credentials not configured")
            return None
        
        url = "https://api.pinata.cloud/pinning/pinFileToIPFS"
        
        headers = {
            "Authorization": f"Bearer {self.pinata_jwt}"
        } if self.pinata_jwt else {
            "pinata_api_key": self.pinata_api_key,
            "pinata_secret_api_key": self.pinata_secret_key
        }
        
        with open(file_path, 'rb') as f:
            files = {'file': f}
            response = requests.post(url, files=files, headers=headers)
        
        if response.status_code == 200:
            cid = response.json()['IpfsHash']
            logger.info(f"📤 Uploaded to Pinata: {cid}")
            return cid
        else:
            logger.error(f"❌ Pinata upload failed: {response.text}")
            return None
    
    def _upload_json_to_pinata(self, data: Dict) -> Optional[str]:
        """Upload JSON to Pinata service"""
        import requests
        
        if not self.pinata_jwt and not (self.pinata_api_key and self.pinata_secret_key):
            logger.error("❌ Pinata credentials not configured")
            return None
        
        url = "https://api.pinata.cloud/pinning/pinJSONToIPFS"
        
        headers = {
            "Authorization": f"Bearer {self.pinata_jwt}",
            "Content-Type": "application/json"
        } if self.pinata_jwt else {
            "pinata_api_key": self.pinata_api_key,
            "pinata_secret_api_key": self.pinata_secret_key,
            "Content-Type": "application/json"
        }
        
        response = requests.post(url, json=data, headers=headers)
        
        if response.status_code == 200:
            cid = response.json()['IpfsHash']
            logger.info(f"📤 Uploaded JSON to Pinata: {cid}")
            return cid
        else:
            logger.error(f"❌ Pinata JSON upload failed: {response.text}")
            return None
    
    def _pin_to_pinata(self, cid: str) -> bool:
        """Pin existing hash on Pinata"""
        import requests
        
        url = "https://api.pinata.cloud/pinning/pinByHash"
        
        headers = {
            "Authorization": f"Bearer {self.pinata_jwt}",
            "Content-Type": "application/json"
        } if self.pinata_jwt else {
            "pinata_api_key": self.pinata_api_key,
            "pinata_secret_api_key": self.pinata_secret_key
        }
        
        payload = {"hashToPin": cid}
        response = requests.post(url, json=payload, headers=headers)
        
        return response.status_code == 200


# Singleton instance
_ipfs_service = None


def get_ipfs_service() -> IPFSService:
    """Get or create IPFS service singleton"""
    global _ipfs_service
    if _ipfs_service is None:
        use_pinata = os.getenv('USE_PINATA', 'true').lower() == 'true'
        _ipfs_service = IPFSService(use_pinata=use_pinata)
    return _ipfs_service
