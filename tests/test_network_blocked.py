import socket

import pytest

from tests.conftest import NetworkBlockedError


def test_looking_up_a_host_is_refused() -> None:
    with pytest.raises(NetworkBlockedError):
        socket.create_connection(("example.com", 443), timeout=1)


@pytest.mark.parametrize(
    "family, address", [(socket.AF_INET, ("192.0.2.1", 80)), (socket.AF_INET6, ("2001:db8::1", 80))]
)
def test_connecting_to_an_address_is_refused(family: socket.AddressFamily, address: tuple) -> None:
    with socket.socket(family, socket.SOCK_STREAM) as sock, pytest.raises(NetworkBlockedError):
        sock.connect(address)
    with socket.socket(family, socket.SOCK_STREAM) as sock, pytest.raises(NetworkBlockedError):
        sock.connect_ex(address)


def test_local_socket_pairs_still_work() -> None:
    # asyncio's event loop needs these, so they must not be blocked.
    left, right = socket.socketpair()
    with left, right:
        left.sendall(b"ok")
        assert right.recv(2) == b"ok"
