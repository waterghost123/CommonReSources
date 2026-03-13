# MkDocs 私有化一键部署系统

一套面向 MkDocs 静态站点的私有化一键部署系统，允许通过简单的命令行操作将本地 MkDocs 项目构建并发布到自有云服务器。

## 目录结构

```
mkdocs-deploy-server/     # 服务端代码
  ├── server.py           # Flask 服务端
  ├── .env.example        # 配置示例
  ├── requirements.txt   # Python 依赖
  ├── nginx.conf.example  # Nginx 配置示例
  └── mkdocs-deploy.service  # systemd 服务单元

mkdocs-deploy-client/     # 客户端代码
  ├── deploy.py           # 部署客户端脚本
  ├── .env.example        # 配置示例
  └── requirements.txt   # Python 依赖
```

## 服务端部署

### 1. 安装依赖

```bash
cd mkdocs-deploy-server
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp .env.example .env
nano .env
```

修改以下配置：
- `DEPLOY_TOKEN`: 设置安全的认证 Token（建议使用 `openssl rand -hex 32` 生成）
- `TARGET_DIR`: 部署目标目录（如 `/var/www/html/docs`）
- `MAX_CONTENT_LENGTH`: 最大上传文件大小（字节）

### 3. 创建部署用户

```bash
sudo useradd -r -s /bin/false deployer
sudo mkdir -p /var/www/html/docs
sudo chown -R deployer:deployer /var/www/html/docs
```

### 4. 配置 Systemd 服务

```bash
sudo cp mkdocs-deploy.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable mkdocs-deploy
sudo systemctl start mkdocs-deploy
```

### 5. 配置 Nginx

```bash
sudo cp nginx.conf.example /etc/nginx/sites-available/mkdocs-deploy
sudo ln -s /etc/nginx/sites-available/mkdocs-deploy /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 6. 配置 HTTPS

使用 Let's Encrypt 获取免费 SSL 证书：

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

## 客户端使用

### 1. 安装依赖

```bash
cd mkdocs-deploy-client
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp .env.example .env
nano .env
```

设置：
- `DEPLOY_SERVER`: 服务端地址（如 `https://your-domain.com`）
- `DEPLOY_TOKEN`: 与服务端一致的认证 Token

### 3. 执行部署

```bash
python deploy.py
```

或使用命令行参数：

```bash
python deploy.py --server https://your-domain.com --token YOUR_TOKEN
```

### 高级选项

```bash
python deploy.py --skip-build      # 跳过 mkdocs build
python deploy.py --no-cleanup      # 部署后保留本地压缩包
python deploy.py -f site.tar.gz    # 使用已有压缩包
```

## 安全建议

1. **Token 安全**: 使用强随机 Token，定期更换
2. **HTTPS 强制**: 确保 Nginx 配置 HTTPS 并跳转到 HTTPS
3. **防火墙**: 仅开放必要端口（80, 443）
4. **定期更新**: 及时更新依赖包版本
5. **日志监控**: 定期检查服务日志

## 故障排查

### 服务端日志

```bash
sudo journalctl -u mkdocs-deploy -f
```

### Nginx 错误日志

```bash
sudo tail -f /var/log/nginx/error.log
```

### 测试部署接口

```bash
curl -X POST https://your-domain.com/deploy \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@site.tar.gz"
```

## License

MIT
