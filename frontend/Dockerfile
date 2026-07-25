# =============================================================================
# Frontend Dockerfile — Multi-stage production build
# =============================================================================
# Stage 1: Build React app with Node.js and Vite
# Stage 2: Serve static files with Nginx
# =============================================================================

# ---------- Stage 1: Build ----------
FROM node:20-alpine AS build

WORKDIR /app

# Copy package files first for layer caching
COPY package.json package-lock.json* ./

# Install all dependencies (including devDependencies for Vite/TS)
RUN npm install

# Copy source code
COPY . .

# Build the production bundle
RUN npm run build

# ---------- Stage 2: Serve ----------
FROM nginx:alpine AS serve

# Remove default Nginx site
RUN rm -rf /usr/share/nginx/html/*

# Copy built assets from the build stage
COPY --from=build /app/dist /usr/share/nginx/html

# Copy custom Nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Expose HTTP port
EXPOSE 80

# Health check
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD wget -q -O - http://localhost/ || exit 1

# Start Nginx
CMD ["nginx", "-g", "daemon off;"]
