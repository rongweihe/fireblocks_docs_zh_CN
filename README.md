# Fireblocks 中文开发文档

面向托管钱包、交易和嵌入式钱包开发者的简体中文静态文档站。[阅读中文站](https://rongweihe.github.io/fireblocks_docs_zh_CN/) · [Fireblocks 英文原站](https://developers.fireblocks.com/docs/introduction)

## 内容范围

本次快照采集于 2026 年 12 月 8 日。站点保留开发指南、SDK 与工具、API、更新日志四个栏目和英文文档路径。另附正文引用的 Webhooks v2 迁移指南与按名称分组的数据模型索引。

492 个 REST 端点的 HTTP 方法、路径、操作标识、参数、请求与响应结构来自文档站使用的 [Fireblocks OpenAPI 定义](https://swagger.fireblocks.com/openapi.docs.yaml)。接口页面链接到相应的嵌套模型。版本记录来自[官方更新日志](https://changelog.fireblocks.com/)。

快速入门、金库和钱包、充值提现、交易状态、JWT、幂等、Webhook 验签等重点页面已按英文来源逐节核对。其他长篇指南使用本地模型辅助翻译，在标题旁标注“机器初译”。查看金额、单位、签名要求、弃用日期等精确条件时，可用“英文原文”对照官方资料。代码标识符和截图中的控制台界面文字保留英文。部分接入示例经改写，示例中形似完整私钥、已签名 JWT 或云访问密钥 ID 的值以占位符代替。

## 本地构建

需要 Python 3.9 或更高版本。中文正文、静态资源和 API 数据均保存在仓库中。

```sh
python3 scripts/build.py
python3 scripts/check.py dist
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

从 [本地预览](http://127.0.0.1:8000/) 进入站点。生成物在 `dist/`，可部署在域名根目录或仓库名称对应的子路径。搜索在浏览器中读取本域的静态索引，正文和导航由 HTML 直接提供。文档页的示例仅供阅读和复制。

## 内容维护与发布

- `data/edited/` 存放逐节核对的中文 HTML 片段，文件层级对应原文 URL。
- `data/articles/` 存放其余指南译文。`data/*-nav.json` 维护目录，`data/aliases.json` 将旧地址对应到当前文档或本地下载文件。
- `data/api.json` 和 `data/schemas.json` 包含接口契约。接口方法、状态码、枚举或必填项变更时，应对照同一版本的官方规范。
- `static/` 包含页面样式、搜索、代码标签页、图标与图示。`scripts/build.py` 生成独立 HTML，`scripts/check.py` 校验站内文件、锚点与搜索索引。

推送至 `main` 后，仓库的 GitHub Actions 会构建并校验静态文件，再发布到 GitHub Pages。后续文档更新随仓库提交发布。
