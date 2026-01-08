// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC721/extensions/ERC721URIStorage.sol";
import "@openzeppelin/contracts/access/Ownable.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import "@openzeppelin/contracts/utils/Counters.sol";

/**
 * @title AuthenticityToken
 * @dev ERC-721 NFT representing media authenticity certificates
 * @notice Each token represents a verified media file with immutable forensic data
 * Part of the Anti-Gravity Forensic Framework
 */
contract AuthenticityToken is ERC721URIStorage, Ownable, ReentrancyGuard {
    using Counters for Counters.Counter;
    
    // ==================== STATE VARIABLES ====================
    
    Counters.Counter private _tokenIds;
    
    // Struct to store verification data
    struct VerificationData {
        string ipfsHash;           // IPFS CID of original media
        string metadataUri;        // IPFS CID of metadata JSON
        uint256 authenticityScore; // 0-100 score
        uint256 timestamp;         // Verification timestamp
        address verifiedBy;        // Verifier address
        string confidence;         // HIGH, MEDIUM, LOW
        bool exists;               // Check if token exists
    }
    
    // Mapping from token ID to verification data
    mapping(uint256 => VerificationData) public verificationData;
    
    // Mapping from IPFS hash to token ID (prevent duplicates)
    mapping(string => uint256) public ipfsHashToTokenId;
    
    // Mapping of authorized verifiers
    mapping(address => bool) public authorizedVerifiers;
    
    // Minimum score to be considered authentic
    uint256 public minimumAuthenticityScore = 50;
    
    // Total tokens minted
    uint256 public totalMinted;
    
    // ==================== EVENTS ====================
    
    event TokenMinted(
        uint256 indexed tokenId,
        string ipfsHash,
        uint256 authenticityScore,
        address indexed recipient,
        address indexed verifiedBy,
        string confidence
    );
    
    event MediaReverified(
        uint256 indexed tokenId,
        uint256 newScore,
        string newConfidence,
        uint256 timestamp
    );
    
    event VerifierAuthorized(address indexed verifier);
    event VerifierRevoked(address indexed verifier);
    event MinimumScoreUpdated(uint256 newScore);
    
    // ==================== MODIFIERS ====================
    
    modifier onlyAuthorized() {
        require(
            authorizedVerifiers[msg.sender] || msg.sender == owner(),
            "Not authorized to verify media"
        );
        _;
    }
    
    // ==================== CONSTRUCTOR ====================
    
    constructor() ERC721("Anti-Gravity Authenticity Token", "AGAT") Ownable(msg.sender) {
        // Owner is automatically authorized
        authorizedVerifiers[msg.sender] = true;
    }
    
    // ==================== MAIN FUNCTIONS ====================
    
    /**
     * @dev Mint a new authenticity token
     * @param recipient Address to receive the token
     * @param ipfsHash IPFS CID of the original media
     * @param metadataUri IPFS CID of the metadata JSON
     * @param authenticityScore 0-100 authenticity score
     * @param confidence Confidence level (HIGH, MEDIUM, LOW)
     * @return tokenId The ID of the newly minted token
     */
    function mintAuthenticityToken(
        address recipient,
        string memory ipfsHash,
        string memory metadataUri,
        uint256 authenticityScore,
        string memory confidence
    ) public onlyAuthorized nonReentrant returns (uint256) {
        require(recipient != address(0), "Invalid recipient address");
        require(bytes(ipfsHash).length > 0, "IPFS hash cannot be empty");
        require(bytes(metadataUri).length > 0, "Metadata URI cannot be empty");
        require(authenticityScore <= 100, "Score must be between 0 and 100");
        require(ipfsHashToTokenId[ipfsHash] == 0, "Media already verified");
        
        _tokenIds.increment();
        uint256 newTokenId = _tokenIds.current();
        
        // Mint the token
        _safeMint(recipient, newTokenId);
        _setTokenURI(newTokenId, metadataUri);
        
        // Store verification data
        verificationData[newTokenId] = VerificationData({
            ipfsHash: ipfsHash,
            metadataUri: metadataUri,
            authenticityScore: authenticityScore,
            timestamp: block.timestamp,
            verifiedBy: msg.sender,
            confidence: confidence,
            exists: true
        });
        
        // Map IPFS hash to token ID
        ipfsHashToTokenId[ipfsHash] = newTokenId;
        totalMinted++;
        
        emit TokenMinted(
            newTokenId,
            ipfsHash,
            authenticityScore,
            recipient,
            msg.sender,
            confidence
        );
        
        return newTokenId;
    }
    
    /**
     * @dev Update verification data for re-analysis
     * @param tokenId Token ID to update
     * @param newScore New authenticity score
     * @param newConfidence New confidence level
     */
    function reverifyMedia(
        uint256 tokenId,
        uint256 newScore,
        string memory newConfidence
    ) public onlyAuthorized {
        require(_ownerOf(tokenId) != address(0), "Token does not exist");
        require(newScore <= 100, "Score must be between 0 and 100");
        
        verificationData[tokenId].authenticityScore = newScore;
        verificationData[tokenId].confidence = newConfidence;
        verificationData[tokenId].timestamp = block.timestamp;
        
        emit MediaReverified(tokenId, newScore, newConfidence, block.timestamp);
    }
    
    /**
     * @dev Check if media is authentic based on minimum score
     * @param tokenId Token ID to check
     * @return isAuthentic Whether media meets minimum authenticity threshold
     * @return score The authenticity score
     */
    function isAuthentic(uint256 tokenId) 
        public 
        view 
        returns (bool isAuthentic, uint256 score) 
    {
        require(verificationData[tokenId].exists, "Token does not exist");
        
        score = verificationData[tokenId].authenticityScore;
        isAuthentic = score >= minimumAuthenticityScore;
        
        return (isAuthentic, score);
    }
    
    /**
     * @dev Check if media is likely a deepfake
     * @param tokenId Token ID to check
     * @return isDeepfake True if score is below 50
     */
    function isDeepfake(uint256 tokenId) public view returns (bool) {
        require(verificationData[tokenId].exists, "Token does not exist");
        return verificationData[tokenId].authenticityScore < 50;
    }
    
    /**
     * @dev Get full verification details for a token
     * @param tokenId Token ID to query
     * @return data Complete verification data
     */
    function getVerificationData(uint256 tokenId) 
        public 
        view 
        returns (VerificationData memory data) 
    {
        require(verificationData[tokenId].exists, "Token does not exist");
        return verificationData[tokenId];
    }
    
    /**
     * @dev Check if IPFS hash has been verified
     * @param ipfsHash IPFS CID to check
     * @return exists Whether hash has been verified
     * @return tokenId Associated token ID (0 if not verified)
     */
    function isVerified(string memory ipfsHash) 
        public 
        view 
        returns (bool exists, uint256 tokenId) 
    {
        tokenId = ipfsHashToTokenId[ipfsHash];
        exists = tokenId != 0;
        return (exists, tokenId);
    }
    
    // ==================== ADMIN FUNCTIONS ====================
    
    /**
     * @dev Authorize a new verifier address
     * @param verifier Address to authorize
     */
    function authorizeVerifier(address verifier) public onlyOwner {
        require(verifier != address(0), "Invalid address");
        require(!authorizedVerifiers[verifier], "Already authorized");
        
        authorizedVerifiers[verifier] = true;
        emit VerifierAuthorized(verifier);
    }
    
    /**
     * @dev Revoke verifier authorization
     * @param verifier Address to revoke
     */
    function revokeVerifier(address verifier) public onlyOwner {
        require(authorizedVerifiers[verifier], "Not an authorized verifier");
        require(verifier != owner(), "Cannot revoke owner");
        
        authorizedVerifiers[verifier] = false;
        emit VerifierRevoked(verifier);
    }
    
    /**
     * @dev Update minimum authenticity score threshold
     * @param newScore New minimum score (0-100)
     */
    function updateMinimumScore(uint256 newScore) public onlyOwner {
        require(newScore <= 100, "Score must be between 0 and 100");
        minimumAuthenticityScore = newScore;
        emit MinimumScoreUpdated(newScore);
    }
    
    /**
     * @dev Get current token ID counter
     * @return Current token count
     */
    function getCurrentTokenId() public view returns (uint256) {
        return _tokenIds.current();
    }
    
    /**
     * @dev Override to prevent token transfers (soulbound)
     * Remove this function if you want tokens to be transferable
     */
    function _update(address to, uint256 tokenId, address auth)
        internal
        override
        returns (address)
    {
        address from = _ownerOf(tokenId);
        
        // Allow minting (from == address(0)) but prevent transfers
        if (from != address(0) && to != address(0)) {
            revert("Authenticity tokens are non-transferable");
        }
        
        return super._update(to, tokenId, auth);
    }
}
