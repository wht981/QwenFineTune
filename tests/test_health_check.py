from android_gui_agent.environment.health_check import check_grpc_port


def test_check_grpc_port_fails_for_closed_port() -> None:
    result = check_grpc_port("127.0.0.1", 9, 0.05)
    assert result.ok is False
