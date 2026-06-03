FROM node:22-alpine

WORKDIR /app

# 不执行 npm install — 依赖通过 volume 从宿主挂载
COPY package.json ./

EXPOSE 5173

CMD ["npx", "vite", "--host", "0.0.0.0", "--port", "5173"]
