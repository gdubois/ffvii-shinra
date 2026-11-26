#
# ff7.lzss - LZSS compression and decompression algorithms
#
# Copyright (C) Christian Bauer <www.cebix.net>
#
# Permission to use, copy, modify, and/or distribute this software for any
# purpose with or without fee is hereby granted, provided that the above
# copyright notice and this permission notice appear in all copies.
#


# Final Fantasy VII uses references with 12-bit offsets and 4-bit lengths,
# corresponding to a 4096-byte window, and reference lengths in the range
# 3..18 bytes.
WSIZE = 0x1000  # window size
WMASK = 0x0FFF  # window offset bit mask

MAX_REF_LEN = 18  # maximum reference length
MIN_REF_LEN = 3  # minimum reference length


def decompress(data: bytes | bytearray) -> bytearray:
    """Decompress an 8-bit string from LZSS format into a bytearray."""

    # Input offset and input size
    i = 0
    dataSize = len(data)

    # Output offset and output data
    j = 0
    output = bytearray()

    while i < dataSize:
        # Read next flags byte
        flags = data[i]
        i += 1

        # Process 8 literals or references
        for bit in range(8):
            if i >= dataSize:
                break

            if flags & (1 << bit):
                # Copy literal value
                output.append(data[i])
                i += 1
                j += 1

            else:
                # Resolve dictionary reference
                # (strange encoding: lower 8 bits of offset in first byte,
                # upper 4 bits of offset in upper 4 bits of second byte)
                if i + 1 >= dataSize:
                    break  # truncated stream: trailing token incomplete
                offset = data[i] | ((data[i + 1] & 0xF0) << 4)
                length = (data[i + 1] & 0x0F) + MIN_REF_LEN
                i += 2

                ref = j - ((j + 0xFEE - offset) & 0xFFF)
                while length > 0:
                    if ref < 0 or ref >= j:  # before start / self at head: 0 bytes
                        output.append(0)
                    else:
                        output.append(output[ref])

                    j += 1
                    ref += 1
                    length -= 1

    return output


class Dictionary:
    """Dictionary for LZSS compression."""

    def __init__(self) -> None:
        """Initialize the dictionary."""

        # For each reference length there is one dictionary mapping substrings
        # to dictionary offsets.
        self.d: list[dict[bytes, int]] = [{} for i in range(MAX_REF_LEN + 1)]
        self.ptr = 0

        # For each reference length there is also a reverse dictionary
        # mapping dictionary offsets to substrings. This makes removing
        # dictionary entries more efficient.
        self.r: list[dict[int, bytes]] = [{} for i in range(MAX_REF_LEN + 1)]

    def add(self, s: bytes | bytearray) -> None:
        """Add all initial substrings of s to the dictionary."""
        s = bytes(s)

        maxLength = MAX_REF_LEN
        maxLength = min(maxLength, len(s))

        offset = self.ptr

        # Generate all substrings
        for length in range(MIN_REF_LEN, maxLength + 1):
            substr = s[:length]

            # Remove obsolete mapping, if present
            try:
                prevOffset = self.d[length][substr]
                del self.r[length][prevOffset]
            except KeyError:
                pass

            try:
                prevSubstr = self.r[length][offset]
                del self.d[length][prevSubstr]
            except KeyError:
                pass

            # Add new mapping
            self.d[length][substr] = offset
            self.r[length][offset] = substr

        # Advance dictionary pointer
        self.ptr = (self.ptr + 1) & WMASK

    def find(self, s: bytes | bytearray) -> tuple[int, int]:
        """Find the longest initial substring of s in the dictionary.

        Returns an (offset, length) tuple if found; raises KeyError if not.
        """
        s = bytes(s)

        maxLength = MAX_REF_LEN
        maxLength = min(maxLength, len(s))

        for length in range(maxLength, MIN_REF_LEN - 1, -1):
            substr = s[:length]

            try:
                offset = self.d[length][substr]
                # the FF7 LZSS decompressor can't handle this case
                if offset != self.ptr:
                    return (offset, length)
            except KeyError:
                pass

        raise KeyError


def compress(data: bytes | bytearray) -> bytearray:
    """Compress an 8-bit string to LZSS format, returning a bytearray."""
    dictionary = Dictionary()

    # Prime the dictionary
    dictionary.ptr = WSIZE - 2 * MAX_REF_LEN
    for i in range(MAX_REF_LEN):
        dictionary.add(b"\0" * (MAX_REF_LEN - i) + data[:i])

    # Output data
    output = bytearray()

    i = 0
    dataSize = len(data)

    while i < dataSize:
        # Accumulated output chunk
        accum = bytearray()

        # Process 8 literals or references at a time
        flags = 0
        for bit in range(8):
            if i >= dataSize:
                break

            # Next substring in dictionary?
            try:
                substr = data[i : i + MAX_REF_LEN]
                offset, length = dictionary.find(substr)

                # Yes, append dictionary reference
                accum.append(offset & 0xFF)
                accum.append(((offset >> 4) & 0xF0) | (length - MIN_REF_LEN))

                # Update dictionary
                for j in range(length):
                    dictionary.add(data[i + j : i + j + MAX_REF_LEN])

                i += length

            except KeyError:
                # Append literal value
                v = data[i]
                accum.append(v)

                flags |= 1 << bit

                # Update dictionary
                dictionary.add(data[i : i + MAX_REF_LEN])

                i += 1

        # Chunk complete, add to output
        output.append(flags)
        output.extend(accum)

    return output
