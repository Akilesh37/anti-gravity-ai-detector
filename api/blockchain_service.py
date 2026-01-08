"""
Anti-Gravity Forensic Framework - Blockchain Service
Handles Web3 interactions for NFT minting and smart contract operations
"""

from web3 import Web3
from web3.middleware import geth_poa_middleware
import json
import os
import logging
from typing import Dict, Optional, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)


class BlockchainService:
    """
    Service for interacting with Anti-Gravity smart contracts
    Handles NFT minting and media registry operations
    """
    
    def __init__(self):
        """Initialize blockchain service with Web3 provider"""
        self.w3 = None
        self.account = None
        self.nft_contract = None
        self.registry_contract = None
        
        self._initialize_web3()
        self._load_contracts()
    
    def _initialize_web3(self):
        """Connect to Polygon network"""
        try:
            # Get RPC URL from environment
            rpc_url = os.getenv('POLYGON_MUMBAI_RPC', 'https://rpc-mumbai.maticvigil.com')
            
            # Connect to network
            self.w3 = Web3(Web3.HTTPProvider(rpc_url))
            
            # Add PoA middleware for Polygon
            self.w3.middleware_onion.inject(geth_poa_middleware, layer=0)
            
            if not self.w3.is_connected():
                logger.error("❌ Failed to connect to blockchain network")
                return
            
            logger.info(f"✅ Connected to blockchain (Chain ID: {self.w3.eth.chain_id})")
            
            # Load account from private key
            private_key = os.getenv('PRIVATE_KEY')
            if private_key:
                if not private_key.startswith('0x'):
                    private_key = '0x' + private_key
                self.account = self.w3.eth.account.from_key(private_key)
                logger.info(f"✅ Loaded account: {self.account.address}")
            else:
                logger.warning("⚠️  No private key configured")
                
        except Exception as e:
            logger.error(f"❌ Failed to initialize Web3: {e}")
    
    def _load_contracts(self):
        """Load smart contract ABIs and addresses"""
        try:
            # Load NFT contract
            nft_address = os.getenv('AUTHENTICITY_TOKEN_ADDRESS')
            if nft_address:
                nft_abi = self._load_abi('AuthenticityToken')
                if nft_abi:
                    self.nft_contract = self.w3.eth.contract(
                        address=Web3.to_checksum_address(nft_address),
                        abi=nft_abi
                    )
                    logger.info(f"✅ Loaded NFT contract at {nft_address}")
            
            # Load registry contract
            registry_address = os.getenv('CONTRACT_ADDRESS')
            if registry_address:
                registry_abi = self._load_abi('AntiGravityMedia')
                if registry_abi:
                    self.registry_contract = self.w3.eth.contract(
                        address=Web3.to_checksum_address(registry_address),
                        abi=registry_abi
                    )
                    logger.info(f"✅ Loaded registry contract at {registry_address}")
                    
        except Exception as e:
            logger.error(f"❌ Failed to load contracts: {e}")
    
    def _load_abi(self, contract_name: str) -> Optional[list]:
        """Load contract ABI from compiled artifacts"""
        try:
            # Try multiple possible paths
            possible_paths = [
                Path(f'artifacts/contracts/{contract_name}.sol/{contract_name}.json'),
                Path(f'../artifacts/contracts/{contract_name}.sol/{contract_name}.json'),
                Path(f'contracts/artifacts/{contract_name}.json')
            ]
            
            for abi_path in possible_paths:
                if abi_path.exists():
                    with open(abi_path, 'r') as f:
                        artifact = json.load(f)
                        return artifact['abi']
            
            logger.warning(f"⚠️  Could not find ABI for {contract_name}")
            return None
            
        except Exception as e:
            logger.error(f"❌ Failed to load ABI for {contract_name}: {e}")
            return None
    
    def mint_nft(
        self,
        recipient: str,
        ipfs_hash: str,
        metadata_uri: str,
        authenticity_score: int,
        confidence: str
    ) -> Optional[Dict]:
        """
        Mint an authenticity NFT
        
        Args:
            recipient: Wallet address to receive the NFT
            ipfs_hash: IPFS CID of the original media
            metadata_uri: IPFS CID of the metadata JSON
            authenticity_score: 0-100 score
            confidence: HIGH, MEDIUM, or LOW
            
        Returns:
            Transaction receipt dict or None if failed
        """
        if not self.nft_contract or not self.account:
            logger.error("❌ NFT contract or account not initialized")
            return None
        
        try:
            # Build transaction
            tx = self.nft_contract.functions.mintAuthenticityToken(
                Web3.to_checksum_address(recipient),
                ipfs_hash,
                f"ipfs://{metadata_uri}",
                authenticity_score,
                confidence
            ).build_transaction({
                'from': self.account.address,
                'nonce': self.w3.eth.get_transaction_count(self.account.address),
                'gas': 500000,
                'gasPrice': self.w3.eth.gas_price
            })
            
            # Sign transaction
            signed_tx = self.w3.eth.account.sign_transaction(tx, self.account.key)
            
            # Send transaction
            logger.info("📤 Sending NFT minting transaction...")
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)
            
            # Wait for receipt
            logger.info(f"⏳ Waiting for transaction {tx_hash.hex()}...")
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
            
            if receipt['status'] == 1:
                # Extract token ID from logs
                token_id = self._extract_token_id(receipt)
                
                logger.info(f"✅ NFT minted successfully! Token ID: {token_id}")
                
                return {
                    'transaction_hash': tx_hash.hex(),
                    'token_id': token_id,
                    'block_number': receipt['blockNumber'],
                    'gas_used': receipt['gasUsed'],
                    'status': 'success'
                }
            else:
                logger.error("❌ Transaction failed")
                return None
                
        except Exception as e:
            logger.error(f"❌ Failed to mint NFT: {e}")
            return None
    
    def _extract_token_id(self, receipt: Dict) -> Optional[int]:
        """Extract token ID from transaction receipt"""
        try:
            # Parse logs for TokenMinted event
            logs = self.nft_contract.events.TokenMinted().process_receipt(receipt)
            if logs:
                return logs[0]['args']['tokenId']
            return None
        except Exception as e:
            logger.warning(f"Could not extract token ID: {e}")
            return None
    
    def verify_nft(self, token_id: int) -> Optional[Dict]:
        """
        Get verification data for an NFT
        
        Args:
            token_id: Token ID to query
            
        Returns:
            Verification data dict or None if failed
        """
        if not self.nft_contract:
            logger.error("❌ NFT contract not initialized")
            return None
        
        try:
            data = self.nft_contract.functions.getVerificationData(token_id).call()
            
            return {
                'ipfs_hash': data[0],
                'metadata_uri': data[1],
                'authenticity_score': data[2],
                'timestamp': data[3],
                'verified_by': data[4],
                'confidence': data[5]
            }
        except Exception as e:
            logger.error(f"❌ Failed to get verification data: {e}")
            return None
    
    def check_if_verified(self, ipfs_hash: str) -> Tuple[bool, Optional[int]]:
        """
        Check if media has already been verified
        
        Args:
            ipfs_hash: IPFS CID to check
            
        Returns:
            Tuple of (exists, token_id)
        """
        if not self.nft_contract:
            return False, None
        
        try:
            exists, token_id = self.nft_contract.functions.isVerified(ipfs_hash).call()
            return exists, token_id if exists else None
        except Exception as e:
            logger.error(f"❌ Failed to check verification status: {e}")
            return False, None
    
    def register_media(
        self,
        ipfs_hash: str,
        score: int,
        confidence: str
    ) -> Optional[Dict]:
        """
        Register media in the legacy registry contract
        
        Args:
            ipfs_hash: IPFS CID
            score: Authenticity score
            confidence: Confidence level
            
        Returns:
            Transaction receipt or None
        """
        if not self.registry_contract or not self.account:
            logger.error("❌ Registry contract or account not initialized")
            return None
        
        try:
            tx = self.registry_contract.functions.registerMedia(
                ipfs_hash,
                score,
                confidence
            ).build_transaction({
                'from': self.account.address,
                'nonce': self.w3.eth.get_transaction_count(self.account.address),
                'gas': 300000,
                'gasPrice': self.w3.eth.gas_price
            })
            
            signed_tx = self.w3.eth.account.sign_transaction(tx, self.account.key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)
            
            logger.info(f"⏳ Waiting for registry transaction {tx_hash.hex()}...")
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
            
            if receipt['status'] == 1:
                logger.info("✅ Media registered in legacy registry")
                return {
                    'transaction_hash': tx_hash.hex(),
                    'block_number': receipt['blockNumber'],
                    'status': 'success'
                }
            else:
                logger.error("❌ Registry transaction failed")
                return None
                
        except Exception as e:
            logger.error(f"❌ Failed to register media: {e}")
            return None
    
    def estimate_gas(self, operation: str = 'mint') -> Optional[int]:
        """Estimate gas cost for operations"""
        try:
            if operation == 'mint':
                return self.w3.eth.gas_price * 500000
            elif operation == 'register':
                return self.w3.eth.gas_price * 300000
            return None
        except:
            return None
    
    def get_balance(self) -> Optional[float]:
        """Get account balance in MATIC"""
        if not self.account:
            return None
        
        try:
            balance_wei = self.w3.eth.get_balance(self.account.address)
            return self.w3.from_wei(balance_wei, 'ether')
        except Exception as e:
            logger.error(f"❌ Failed to get balance: {e}")
            return None


# Singleton instance
_blockchain_service = None


def get_blockchain_service() -> BlockchainService:
    """Get or create blockchain service singleton"""
    global _blockchain_service
    if _blockchain_service is None:
        _blockchain_service = BlockchainService()
    return _blockchain_service
