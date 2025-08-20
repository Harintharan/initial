// require("@nomicfoundation/hardhat-toolbox");

// module.exports = {
//   solidity: "0.8.28",
//   networks: {
//     ganache: {
//       url: "http://127.0.0.1:7545", 
//       accounts: [
//         "0xac3c6a6c153d3bbea43eebd0d4d9263764787abb265781408bef4e1b0502334a" 
//       ]
//     }
//   }
// };


require("@nomicfoundation/hardhat-toolbox");
require("dotenv").config();

const SEPOLIA_RPC_URL = process.env.SEPOLIA_RPC_URL;  // from Infura/Alchemy/...
const PRIVATE_KEY = process.env.PRIVATE_KEY;          // 0x...

module.exports = {
  solidity: "0.8.28",
  networks: {
    sepolia: {
      url: SEPOLIA_RPC_URL,
      accounts: PRIVATE_KEY ? [PRIVATE_KEY] : [],
      chainId: 11155111
    },
    // keep ganache for local
    // ganache: {
    //   url: "http://127.0.0.1:7545",
    //   accounts: [process.env.GANACHE_PRIVKEY || ""]
    // }
  },
  gasReporter: {
    enabled: true,
    currency: "USD",
    coinmarketcap: process.env.CMC_API_KEY, // optional
    outputFile: "gas-report.txt",
    noColors: true,
    token: "ETH"
  },
};