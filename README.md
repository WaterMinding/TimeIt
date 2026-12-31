# TimeIt

用 Flet + SQLModel 写的本地时间记录应用，界面针对手机优化。

## 功能

- 事项管理：新建、编辑、删除
- 时间记录：对每个事项开始计时、结束计时，结束后生成一条记录
- 记录管理：在事项详情页查看并删除历史记录
- 每个事项显示所有历史记录的平均时长

## 安装依赖

需要 Python 3.11+，项目使用 `TimeIt` conda 环境。依赖的精确版本固定在
`pyproject.toml` 里：

```bash
conda activate TimeIt
pip install 'flet[all]==1.1.4' 'sqlmodel==0.0.51'
```

## 运行

### 桌面（本地窗口）

```bash
flet run main.py
```

### 手机（Flet App 扫码连接）

确保手机和电脑在同一局域网，然后：

```bash
flet run --android main.py   # Android 手机
flet run --ios main.py       # iPhone
```

终端会打印二维码，用手机上的 Flet App 扫码即可打开（Android 也可直接用
相机扫码）。此时代码仍运行在电脑上，数据存在电脑上项目目录的
`.flet/storage/data/timeit.db`。

### 打包成安卓安装包（可选）

```bash
flet build apk
```

打包后应用运行在手机上，数据保存在系统分配给应用的数据目录
（`FLET_APP_STORAGE_DATA` 下的 `timeit.db`）。

## 数据

- SQLite 数据库，由 SQLModel 管理，启动时自动建表
- 数据目录由 `FLET_APP_STORAGE_DATA` 决定：`flet run` 开发运行时为项目下的
  `.flet/storage/data/`（数据库即 `.flet/storage/data/timeit.db`）；未设置
  该变量时回退到 `data/timeit.db`；打包后的应用使用系统分配的应用私有目录
- 表：`item`（事项）与 `record`（时间记录），删除事项会级联删除记录

## 常见问题（WSL）

- **首次运行打印 `Preparing Flet ...` 后报 `SSL: CERTIFICATE_VERIFY_FAILED`**
  ：桌面客户端首次使用需从 GitHub 下载。若系统装有带自签证书的网络加速器
  （如 Watt Toolkit/SteamTools），conda 自带的证书包不信任它。用系统证书包
  运行一次即可（客户端会缓存，之后无需再带该变量）：

  ```bash
  env SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt flet run main.py
  ```

  也可持久化到环境：
  `conda env config vars set SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt -n TimeIt`，
  重开终端后生效。
- **WSLg 下桌面窗口打开后闪退**：Flutter 的 Impeller 渲染器在 WSLg 上不稳定，
  已在 `pyproject.toml` 配置 `[tool.flet.linux] impeller = false` 改用 Skia；
  其他平台如遇同样问题可加 `--no-impeller`。

## 文件说明

- `store.py`：SQLModel 模型、`Store` 数据访问、平均值与时长格式化
- `main.py`：Flet 界面与事件处理，入口为 `ft.run(main)`
- `pyproject.toml`：项目元数据与依赖
