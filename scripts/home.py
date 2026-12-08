"""按英文首页的顺序呈现中文入口卡与接入步骤。"""
from html import escape


def introduction(link, icon):
    def cards(items, extra=""):
        return '<div class="cards ' + extra + '">' + ''.join(
            f'<a class="card" href="{link(path)}">{icon(symbol)}<h3>{escape(name)}</h3><p>{escape(body)}</p></a>'
            for name, path, symbol, body in items
        ) + '</div>'

    start = cards([
        ("快速入门", "/docs/quickstart", "rocket", "连接 AI 助手，配置 API 密钥，通过 SDK 或 CLI 发起第一次调用。"),
        ("API 参考", "/reference/api-overview", "code", "查阅 REST API 的请求参数、响应字段和代码示例。"),
        ("了解 Fireblocks", "/docs/what-is-fireblocks", "shield-check", "了解平台架构、安全模型，以及钱包和工作区的基本概念。"),
        ("SDK 与开发工具", "/reference/typescript-sdk", "wrench", "使用 TypeScript、Python、Java SDK、Fireblocks CLI 及 Postman 工具。"),
    ])
    cases = cards([
        ("钱包即服务", "/docs/wallet-as-a-service", "wallet", "使用 Fireblocks MPC 技术，将非托管钱包嵌入应用。"),
        ("资金管理", "/docs/treasury-management", "building-columns", "管理机构在交易所、DeFi 协议和质押服务中的数字资产。"),
        ("资产代币化", "/docs/tokenization", "coins", "使用智能合约模板发行、管理和分发数字代币。"),
        ("自托管基础设施", "/docs/self-custody-infrastructure", "lock", "使用企业级 MPC 密钥管理构建自托管方案。"),
    ])
    capabilities = cards([
        ("金库账户", "/docs/vault-wallets-vs-embedded-wallets", "vault", "创建和管理直接托管钱包，存放数字资产。"),
        ("交易", "/transactions/create-transactions", "arrow-right-arrow-left", "在不同区块链上转移、兑换和管理资产。"),
        ("Webhook", "/reference/webhooks-overview", "bell", "订阅充值、提现及交易状态变化通知。"),
        ("智能合约", "/docs/interact-with-smart-contracts", "file-contract", "在 EVM 与非 EVM 网络上部署并调用合约。"),
        ("质押", "/docs/stake-assets", "layer-group", "通过 API 质押资产并管理验证者操作。"),
        ("合规", "/docs/identity-and-compliance-overview", "scale-balanced", "在业务流程中接入反洗钱筛查与旅行规则。"),
    ], "three")

    def anchor(path, name):
        return f'<a href="{link(path)}">{name}</a>'

    steps = [
        ("连接 AI 助手", "为 Cursor、Claude Code 或 Codex 等助手接入 " + anchor("/docs/quickstart", "Fireblocks 文档 MCP") + "，开发时即可查阅最新的接口说明。"),
        ("开通沙盒", '<a href="https://www.fireblocks.com/developer-sandbox-sign-up">注册开发者沙盒</a>，获取 API 访问权限和测试凭证。'),
        ("配置身份验证", anchor("/docs/manage-api-keys", "生成证书签名请求（CSR）并配置 API 密钥") + "，使用 JWT 对请求进行签名。"),
        ("选择开发工具", "应用集成可使用 " + anchor("/reference/typescript-sdk", "SDK") + "。在终端操作工作区或为 AI 助手提供命令行工具时，可使用 " + anchor("/docs/fireblocks-cli", "Fireblocks CLI") + "。"),
        ("跟随指南实践", "从" + anchor("/reference/create-vault-account", "创建金库账户") + "开始，再尝试" + anchor("/transactions/create-transactions", "发起交易") + "和" + anchor("/reference/webhooks-overview", "接入 Webhook 通知") + "。"),
    ]
    return (
        '<p class="lead">欢迎来到 Fireblocks 开发者文档。在这里，你可以了解如何将 Fireblocks 接入交易平台、DeFi 应用或嵌入式钱包。</p>'
        + start + '<h2 id="explore-by-use-case">按应用场景探索</h2><p>选择与你的产品相符的集成方案。</p>'
        + cases + '<h2 id="platform-overview">平台概览</h2><p>Fireblocks 为区块链应用提供统一的开发平台和企业级安全能力。</p>'
        + '<h2 id="key-capabilities">核心能力</h2>' + capabilities
        + '<h2 id="start-building">开始开发</h2><ol class="steps">'
        + ''.join(f'<li><strong>{t}</strong><p>{b}</p></li>' for t, b in steps) + '</ol>'
    )
