const hre = require("hardhat");
const fs = require("fs");

async function main() {
    console.log("=" * 70);
    console.log("🚀 Deploying Anti-Gravity Forensic Framework Contracts");
    console.log("=" * 70);

    const [deployer] = await hre.ethers.getSigners();
    const network = await hre.ethers.provider.getNetwork();

    console.log("\n📍 Network Info:");
    console.log("   Name:", network.name);
    console.log("   Chain ID:", network.chainId.toString());
    console.log("   Deployer:", deployer.address);

    const balance = await hre.ethers.provider.getBalance(deployer.address);
    console.log("   Balance:", hre.ethers.formatEther(balance), "MATIC");

    // Deploy AntiGravityMedia Registry
    console.log("\n📝 Deploying AntiGravityMedia Registry...");
    const AntiGravityMedia = await hre.ethers.getContractFactory("AntiGravityMedia");
    const registryContract = await AntiGravityMedia.deploy();
    await registryContract.waitForDeployment();
    const registryAddress = await registryContract.getAddress();
    console.log("✅ AntiGravityMedia deployed to:", registryAddress);

    // Deploy AuthenticityToken NFT
    console.log("\n🎨 Deploying AuthenticityToken NFT...");
    const AuthenticityToken = await hre.ethers.getContractFactory("AuthenticityToken");
    const nftContract = await AuthenticityToken.deploy();
    await nftContract.waitForDeployment();
    const nftAddress = await nftContract.getAddress();
    console.log("✅ AuthenticityToken deployed to:", nftAddress);

    // Display summary
    console.log("\n" + "=" * 70);
    console.log("🎉 Deployment Complete!");
    console.log("=" * 70);
    console.log("\n📋 Contract Addresses:");
    console.log("   Registry (AntiGravityMedia):", registryAddress);
    console.log("   NFT (AuthenticityToken):", nftAddress);

    console.log("\n🔧 Configuration:");
    console.log("   Add these to your .env file:");
    console.log(`   CONTRACT_ADDRESS=${registryAddress}`);
    console.log(`   AUTHENTICITY_TOKEN_ADDRESS=${nftAddress}`);

    console.log("\n🔗 Block Explorer:");
    if (network.chainId.toString() === "80001") {
        console.log("   Registry:", `https://mumbai.polygonscan.com/address/${registryAddress}`);
        console.log("   NFT:", `https://mumbai.polygonscan.com/address/${nftAddress}`);
    } else if (network.chainId.toString() === "137") {
        console.log("   Registry:", `https://polygonscan.com/address/${registryAddress}`);
        console.log("   NFT:", `https://polygonscan.com/address/${nftAddress}`);
    }

    // Save deployment info
    const deploymentInfo = {
        network: network.name,
        chainId: network.chainId.toString(),
        deployer: deployer.address,
        timestamp: new Date().toISOString(),
        contracts: {
            registry: registryAddress,
            nft: nftAddress
        }
    };

    fs.writeFileSync(
        'deployment-info.json',
        JSON.stringify(deploymentInfo, null, 2)
    );
    console.log("\n💾 Deployment info saved to deployment-info.json");

    console.log("\n" + "=" * 70);

    return { registryAddress, nftAddress };
}

main()
    .then(() => process.exit(0))
    .catch((error) => {
        console.error("\n❌ Deployment failed:", error);
        process.exit(1);
    });
