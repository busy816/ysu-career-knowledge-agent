from cli.config import load_config


def test_ysu_config_enables_domain_policy() -> None:
    config = load_config("configs/ysu-career.qdrant.yaml")

    assert config.project == "ysu-career-knowledge-agent"
    assert config.career_policy.enabled is True
    assert config.career_policy.require_official_for_high_risk is True
    assert config.vector_store.custom.qdrant.collection == "ysu_career_demo"
    assert "燕大就业与课程知识助手" in config.synthesis.system_prompt
    assert "演示数据" in config.synthesis.system_prompt
    assert "浣犳槸" not in config.synthesis.system_prompt
