// SPDX-License-Identifier: UNLICENSED
pragma solidity ^0.8.28;

contract SensorData {
    struct SensorReading {
        string sensorType;
        string data;
        uint256 timestamp;
    }

    SensorReading[] public readings;

    event DataStored(string sensorType, string data, uint256 timestamp);

    function storeData(string memory sensorType, string memory data) public {
        readings.push(SensorReading(sensorType, data, block.timestamp));
        emit DataStored(sensorType, data, block.timestamp);
    }

  function storeBatch(string[] memory sensorTypes, string[] memory dataPoints) public {
        require(sensorTypes.length == dataPoints.length, "Mismatched lengths");

        for (uint i = 0; i < sensorTypes.length; i++) {
            readings.push(SensorReading(sensorTypes[i], dataPoints[i], block.timestamp));
            emit DataStored(sensorTypes[i], dataPoints[i], block.timestamp);
        }
    }
    
    function getReading(uint index) public view returns (string memory, string memory, uint256) {
        SensorReading memory r = readings[index];
        return (r.sensorType, r.data, r.timestamp);
    }

    function getCount() public view returns (uint256) {
        return readings.length;
    }}