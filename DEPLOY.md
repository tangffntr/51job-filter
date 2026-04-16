# JobFilter Web 服务器部署教程

## 环境要求

- Linux 服务器（Ubuntu 20.04+ / CentOS 7+ / Debian 10+）
- Docker + Docker Compose
- 至少 1GB 内存，2GB 磁盘空间

## 1. 安装 Docker

```bash
# Ubuntu / Debian
curl -fsSL https://get.docker.com | sh
sudo systemctl enable docker && sudo systemctl start docker

# 将当前用户加入 docker 组（免 sudo）
sudo usermod -aG docker $USER
newgrp docker
```

## 2. 上传项目

将项目上传到服务器：

```bash
# 方式一：git clone（如果仓库在 GitHub/Gitee）
git clone <你的仓库地址> /opt/jobfilter-web
cd /opt/jobfilter-web

# 方式二：直接上传压缩包
scp jobfilter-web.tar.gz user@your-server:/opt/
ssh user@your-server
cd /opt && tar -xzf jobfilter-web.tar.gz
cd /opt/jobfilter-web
```

## 3. 配置环境变量

```bash
# 复制示例配置
cp .env.example .env

# 编辑配置
nano .env
```

**必须修改的项：**

```env
# 改为一个随机字符串（JWT 签名密钥）
SECRET_KEY=你的随机密钥-至少32个字符

# 管理员初始账号（首次启动自动创建）
WEB_USERNAME=admin
WEB_PASSWORD=你的强密码

# 服务端口
SERVER_PORT=8000
```

生成随机密钥：

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

## 4. 一键启动

```bash
docker compose up -d --build
```

首次构建需要 3-5 分钟（安装依赖 + 编译前端）。

查看启动日志：

```bash
docker compose logs -f
```

看到以下信息说明启动成功：

```
INFO: Created admin user: admin
INFO: Uvicorn running on http://0.0.0.0:8000
```

## 5. 验证服务

```bash
# 检查容器状态
docker compose ps

# 测试登录接口
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"你的密码"}'
```

返回 `{"code":0, "data":{"token":"..."}}` 即成功。

## 6. 访问系统

浏览器打开：`http://你的服务器IP:8000`

- 首次登录会强制修改密码
- 登录后在 **用户管理** 页面创建其他用户

## 7. 常用运维命令

```bash
# 查看日志
docker compose logs -f

# 重启服务
docker compose restart

# 停止服务
docker compose down

# 更新代码后重新构建
docker compose up -d --build

# 进入容器调试
docker compose exec jobfilter bash
```

## 8. 数据备份

数据存储在 `./data/` 目录：

```bash
# 备份所有数据库
tar -czf jobfilter-backup-$(date +%Y%m%d).tar.gz data/

# 恢复备份
docker compose down
tar -xzf jobfilter-backup-20260416.tar.gz
docker compose up -d
```

## 9. Nginx 反向代理（可选）

如需域名 + HTTPS 访问：

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

配置 HTTPS（Let's Encrypt）：

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

## 10. 防火墙

```bash
# 如果使用直接访问（无 Nginx）
sudo ufw allow 8000/tcp

# 如果使用 Nginx 反向代理，只开放 80/443
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
```

## 目录结构说明

```
/opt/jobfilter-web/
├── data/                    # 数据目录（持久化）
│   ├── users.db             # 用户认证数据库
│   ├── user_1.db            # 用户1的业务数据
│   └── user_2.db            # 用户2的业务数据
├── docker-compose.yml       # Docker 编排文件
├── Dockerfile               # 镜像构建文件
├── .env                     # 环境变量配置
├── src/                     # 后端源码
├── web-ui/                  # 前端源码
└── chrome-extension/        # Chrome 扩展
```

## 常见问题

**Q: 启动报错 `port 8000 already in use`**
```bash
# 查看占用进程
sudo lsof -i :8000
# 或修改 .env 中的 SERVER_PORT 为其他端口
```

**Q: 前端页面空白**
```bash
# 确认前端已构建（查看构建日志）
docker compose logs jobfilter | grep "build"
# 重新构建
docker compose up -d --build
```

**Q: 忘记管理员密码**
```bash
# 停止服务，删除 users.db，重启会重新创建
docker compose down
rm data/users.db
docker compose up -d
```

**Q: 如何升级**
```bash
git pull
docker compose up -d --build
```
