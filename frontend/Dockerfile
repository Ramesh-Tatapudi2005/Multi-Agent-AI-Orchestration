# =============================================================================
# Frontend Dockerfile — Development mode (Vite dev server)
# =============================================================================
# For production, replace with multi-stage Nginx build
# =============================================================================

FROM node:20-alpine

WORKDIR /app

# Copy package files first for layer caching
COPY package.json package-lock.json* ./

# Install dependencies
RUN npm install

# Copy source code
COPY . .

# Expose Vite dev server port
EXPOSE 3000

# Start Vite dev server
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "3000"]
