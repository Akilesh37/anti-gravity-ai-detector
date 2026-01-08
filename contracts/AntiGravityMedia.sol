// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/access/Ownable.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

/**
 * @title AntiGravityMedia
 * @dev Forensic registry for decentralized chain-of-custody and media authenticity verification
 * @notice Part of the Anti-Gravity Forensic Framework - stores IPFS hashes with immutable 
 *         verification scores, creating a permanent audit trail for digital media authentication
 */
contract AntiGravityMedia is Ownable, ReentrancyGuard {
    
    // ==================== STRUCTS ====================
    
    struct MediaAudit {
        string ipfsHash;          // IPFS content identifier
        uint256 deepfakeScore;    // 0-100 (0 = AI Generated, 100 = Authentic)
        address verifiedBy;       // Address that submitted verification
        uint256 timestamp;        // Block timestamp of registration
        string confidence;        // Confidence level: HIGH, MEDIUM, LOW
        bool exists;              // Flag to check if record exists
    }
    
    // ==================== STATE VARIABLES ====================
    
    // Mapping from IPFS hash to audit record
    mapping(string => MediaAudit) public registry;
    
    // Array of all registered hashes (for enumeration)
    string[] public registeredHashes;
    
    // Mapping to track authorized verifiers
    mapping(address => bool) public authorizedVerifiers;
    
    // Counter for total registrations
    uint256 public totalRegistrations;
    
    // Minimum acceptable score (can be updated by owner)
    uint256 public minimumAuthenticityScore = 50;
    
    // ==================== EVENTS ====================
    
    event MediaRegistered(
        string indexed ipfsHash,
        uint256 deepfakeScore,
        address indexed verifiedBy,
        uint256 timestamp,
        string confidence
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
    
    constructor() Ownable(msg.sender) {
        // Owner is automatically an authorized verifier
        authorizedVerifiers[msg.sender] = true;
    }
    
    // ==================== MAIN FUNCTIONS ====================
    
    /**
     * @dev Register a new media file with its authenticity score
     * @param _ipfsHash IPFS content identifier (CID)
     * @param _score Authenticity score from 0-100
     * @param _confidence Confidence level of the analysis
     */
    function registerMedia(
        string memory _ipfsHash,
        uint256 _score,
        string memory _confidence
    ) public onlyAuthorized nonReentrant {
        require(bytes(_ipfsHash).length > 0, "IPFS hash cannot be empty");
        require(_score <= 100, "Score must be between 0 and 100");
        require(!registry[_ipfsHash].exists, "Media already registered");
        
        registry[_ipfsHash] = MediaAudit({
            ipfsHash: _ipfsHash,
            deepfakeScore: _score,
            verifiedBy: msg.sender,
            timestamp: block.timestamp,
            confidence: _confidence,
            exists: true
        });
        
        registeredHashes.push(_ipfsHash);
        totalRegistrations++;
        
        emit MediaRegistered(
            _ipfsHash,
            _score,
            msg.sender,
            block.timestamp,
            _confidence
        );
    }
    
    /**
     * @dev Verify if a media hash is authentic based on minimum score
     * @param _ipfsHash IPFS content identifier to check
     * @return isAuthentic Whether the media meets minimum authenticity requirements
     * @return score The authenticity score
     */
    function verifyMedia(string memory _ipfsHash) 
        public 
        view 
        returns (bool isAuthentic, uint256 score) 
    {
        require(registry[_ipfsHash].exists, "Media not registered");
        
        MediaAudit memory audit = registry[_ipfsHash];
        score = audit.deepfakeScore;
        isAuthentic = score >= minimumAuthenticityScore;
        
        return (isAuthentic, score);
    }
    
    /**
     * @dev Get full audit details for a media hash
     * @param _ipfsHash IPFS content identifier
     * @return audit Complete MediaAudit struct
     */
    function getAuditDetails(string memory _ipfsHash) 
        public 
        view 
        returns (MediaAudit memory audit) 
    {
        require(registry[_ipfsHash].exists, "Media not registered");
        return registry[_ipfsHash];
    }
    
    /**
     * @dev Check if media is likely a deepfake (score < 50)
     * @param _ipfsHash IPFS content identifier
     * @return isDeepfake True if likely deepfake
     */
    function isDeepfake(string memory _ipfsHash) 
        public 
        view 
        returns (bool) 
    {
        require(registry[_ipfsHash].exists, "Media not registered");
        return registry[_ipfsHash].deepfakeScore < 50;
    }
    
    // ==================== ADMIN FUNCTIONS ====================
    
    /**
     * @dev Authorize a new verifier address
     * @param _verifier Address to authorize
     */
    function authorizeVerifier(address _verifier) public onlyOwner {
        require(_verifier != address(0), "Invalid address");
        require(!authorizedVerifiers[_verifier], "Already authorized");
        
        authorizedVerifiers[_verifier] = true;
        emit VerifierAuthorized(_verifier);
    }
    
    /**
     * @dev Revoke verifier authorization
     * @param _verifier Address to revoke
     */
    function revokeVerifier(address _verifier) public onlyOwner {
        require(authorizedVerifiers[_verifier], "Not an authorized verifier");
        require(_verifier != owner(), "Cannot revoke owner");
        
        authorizedVerifiers[_verifier] = false;
        emit VerifierRevoked(_verifier);
    }
    
    /**
     * @dev Update minimum authenticity score threshold
     * @param _newScore New minimum score (0-100)
     */
    function updateMinimumScore(uint256 _newScore) public onlyOwner {
        require(_newScore <= 100, "Score must be between 0 and 100");
        minimumAuthenticityScore = _newScore;
        emit MinimumScoreUpdated(_newScore);
    }
    
    /**
     * @dev Get total number of registered media
     * @return Total count
     */
    function getTotalRegistrations() public view returns (uint256) {
        return totalRegistrations;
    }
    
    /**
     * @dev Get all registered IPFS hashes
     * @return Array of all hashes
     */
    function getAllHashes() public view returns (string[] memory) {
        return registeredHashes;
    }
}
