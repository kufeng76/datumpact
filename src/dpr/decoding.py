"""Shared request decoding for CLI and local HTTP endpoints."""


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate field")
    return obj
