import socket
import struct
import threading

import numpy as np


ADC_PARAMS = {
    "chirps": 1,
    "rx": 4,
    "tx": 3,
    "samples": 512,
    "IQ": 2,
    "bytes": 2,
}

MAX_PACKET_SIZE = 4096
BYTES_IN_PACKET = 1456

BYTES_IN_FRAME = (
    ADC_PARAMS["chirps"]
    * ADC_PARAMS["rx"]
    * ADC_PARAMS["tx"]
    * ADC_PARAMS["IQ"]
    * ADC_PARAMS["samples"]
    * ADC_PARAMS["bytes"]
)
BYTES_IN_FRAME_CLIPPED = (BYTES_IN_FRAME // BYTES_IN_PACKET) * BYTES_IN_PACKET
PACKETS_IN_FRAME = BYTES_IN_FRAME / BYTES_IN_PACKET
PACKETS_IN_FRAME_CLIPPED = BYTES_IN_FRAME // BYTES_IN_PACKET
UINT16_IN_PACKET = BYTES_IN_PACKET // 2
UINT16_IN_FRAME = BYTES_IN_FRAME // 2


class adcCapThread(threading.Thread):
    def __init__(
        self,
        threadID,
        name,
        static_ip="192.168.33.30",
        adc_ip="192.168.33.180",
        data_port=4098,
        config_port=4096,
        bufferSize=1500,
    ):
        threading.Thread.__init__(self)
        self.whileSign = True
        self.threadID = threadID
        self.name = name
        self.recentCapNum = 0
        self.latestReadNum = 0
        self.nextReadBufferPosition = 0
        self.nextCapBufferPosition = 0
        self.bufferOverWritten = True
        self.bufferSize = bufferSize

        self.cfg_dest = (adc_ip, config_port)
        self.cfg_recv = (static_ip, config_port)
        self.data_recv = (static_ip, data_port)

        self.config_socket = socket.socket(
            socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP
        )
        self.data_socket = socket.socket(
            socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP
        )

        self.data_socket.bind(self.data_recv)
        self.data_socket.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 2**27)

        self.config_socket.bind(self.cfg_recv)

        self.bufferArray = np.zeros(
            (self.bufferSize, BYTES_IN_FRAME // 2), dtype=np.int16
        )
        self.itemNumArray = np.zeros(self.bufferSize, dtype=np.int32)
        self.lostPackeFlagtArray = np.zeros(self.bufferSize, dtype=bool)

    def run(self):
        try:
            self._frame_receiver()
        except (socket.timeout, OSError):
            self.whileSign = False

    def _frame_receiver(self):
        self.data_socket.settimeout(1)
        lost_packets = False
        recentframe = np.zeros(UINT16_IN_FRAME, dtype=np.int16)

        while self.whileSign:
            packet_num, byte_count, packet_data = self._read_data_packet()
            after_packet_count = (byte_count + BYTES_IN_PACKET) % BYTES_IN_FRAME

            if after_packet_count < BYTES_IN_PACKET:
                recentframe[0 : after_packet_count // 2] = packet_data[
                    (BYTES_IN_PACKET - after_packet_count) // 2 :
                ]
                self.recentCapNum = (byte_count + BYTES_IN_PACKET) // BYTES_IN_FRAME
                recentframe_collect_count = after_packet_count
                last_packet_num = packet_num
                break

            last_packet_num = packet_num

        while self.whileSign:
            packet_num, byte_count, packet_data = self._read_data_packet()
            if last_packet_num < packet_num - 1:
                lost_packets = True
                print("Packet Lost! Please discard this data.")
                self.whileSign = False
                return

            if recentframe_collect_count + BYTES_IN_PACKET >= BYTES_IN_FRAME:
                recentframe[recentframe_collect_count // 2 :] = packet_data[
                    : (BYTES_IN_FRAME - recentframe_collect_count) // 2
                ]
                self._store_frame(recentframe)
                self.lostPackeFlagtArray[self.nextCapBufferPosition] = lost_packets
                self.recentCapNum = (byte_count + BYTES_IN_PACKET) // BYTES_IN_FRAME
                recentframe = np.zeros(UINT16_IN_FRAME, dtype=np.int16)
                after_packet_count = (
                    recentframe_collect_count + BYTES_IN_PACKET
                ) % BYTES_IN_FRAME
                recentframe[0 : after_packet_count // 2] = packet_data[
                    (BYTES_IN_PACKET - after_packet_count) // 2 :
                ]
                recentframe_collect_count = after_packet_count
                lost_packets = False
            else:
                after_packet_count = (
                    recentframe_collect_count + BYTES_IN_PACKET
                ) % BYTES_IN_FRAME
                recentframe[
                    recentframe_collect_count // 2 : after_packet_count // 2
                ] = packet_data
                recentframe_collect_count = after_packet_count
            last_packet_num = packet_num

    def getFrame(self):
        if self.latestReadNum != 0:
            if self.bufferOverWritten is True:
                return "bufferOverWritten", -1, False
        else:
            self.bufferOverWritten = False
        nextReadPosition = (self.nextReadBufferPosition + 1) % self.bufferSize
        if self.nextReadBufferPosition == self.nextCapBufferPosition:
            return "wait new frame", -2, False

        readframe = self.bufferArray[self.nextReadBufferPosition]
        self.latestReadNum = self.itemNumArray[self.nextReadBufferPosition]
        lostPacketFlag = self.lostPackeFlagtArray[self.nextReadBufferPosition]
        self.nextReadBufferPosition = nextReadPosition
        return readframe, self.latestReadNum, lostPacketFlag

    def _store_frame(self, recentframe):
        self.bufferArray[self.nextCapBufferPosition] = recentframe
        self.itemNumArray[self.nextCapBufferPosition] = self.recentCapNum
        if (
            (self.nextReadBufferPosition - 1 + self.bufferSize) % self.bufferSize
            == self.nextCapBufferPosition
        ):
            self.bufferOverWritten = True
        self.nextCapBufferPosition += 1
        self.nextCapBufferPosition %= self.bufferSize

    def _read_data_packet(self):
        data, _addr = self.data_socket.recvfrom(MAX_PACKET_SIZE)
        packet_num = struct.unpack("<1l", data[:4])[0]
        byte_count = struct.unpack(">Q", b"\x00\x00" + data[4:10][::-1])[0]
        packet_data = np.frombuffer(data[10:], dtype=np.uint16)
        return packet_num, byte_count, packet_data
