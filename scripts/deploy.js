// const hre = require("hardhat");

// async function main() {
//   const SensorData = await hre.ethers.getContractFactory("SensorData");
//   const sensorData = await SensorData.deploy();  // deploy returns the contract instance
//   await sensorData.waitForDeployment();          // ✅ This is correct in latest Hardhat

//   console.log("✅ Contract deployed to:", await sensorData.getAddress());
// }

// main().catch((error) => {
//   console.error(error);
//   process.exitCode = 1;
// });


const hre = require("hardhat");

async function main() {
  console.log("Network:", hre.network.name);

  const SensorData = await hre.ethers.getContractFactory("SensorData");
  const sensorData = await SensorData.deploy();
  await sensorData.waitForDeployment();

  const addr = await sensorData.getAddress();
  console.log("✅ Contract deployed to:", addr);

  // Optional: send a tiny tx to measure gas on Sepolia
  const tx = await sensorData.storeData("Boot", "Hello Sepolia");
  const receipt = await tx.wait(); // mined receipt

  // All BigInt in ethers v6:
  const gasUsed = receipt.gasUsed;                       // bigint
  const effGasPrice = receipt.effectiveGasPrice ?? 0n;   // bigint
  const weiCost = gasUsed * effGasPrice;                 // bigint
  const ethCost = hre.ethers.formatEther(weiCost);       // string

  console.log("⛽ gasUsed:", gasUsed.toString());
  console.log("⛽ effectiveGasPrice (wei):", effGasPrice.toString());
  console.log("💸 total cost:", weiCost.toString(), "wei  ≈", ethCost, "ETH");
}

main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
