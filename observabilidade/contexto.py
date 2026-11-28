from collections.abc import Mapping

ENV_PROD = "prod"
ENV_DEV = "dev"


def contexto_execucao(ambiente: Mapping[str, str]) -> dict[str, str]:
    na_action = ambiente.get("GITHUB_ACTIONS") == "true"
    contexto = {
        "env": ENV_PROD if na_action else ENV_DEV,
        "origem": "github-actions" if na_action else "local",
    }
    if na_action:
        contexto.update(
            commit=ambiente.get("GITHUB_SHA", "")[:7],
            branch=ambiente.get("GITHUB_REF_NAME", ""),
            run_id=ambiente.get("GITHUB_RUN_ID", ""),
            workflow=ambiente.get("GITHUB_WORKFLOW", ""),
        )
    return {chave: valor for chave, valor in contexto.items() if valor}
