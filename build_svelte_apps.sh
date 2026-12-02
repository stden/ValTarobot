#!/usr/bin/env bash

# Script to build Svelte applications for ValTarobot
# This script builds both the mini-app and admin-panel Svelte applications

# Exit on error
set -e

# Function to log messages with timestamp
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1"
}

# Function to build a Svelte application
build_svelte_app() {
    local app_dir=$1
    local app_name=$2

    log "Building $app_name..."

    # Check if directory exists
    if [ ! -d "$app_dir" ]; then
        log "Error: Directory $app_dir not found"
        return 1
    fi

    # Check if package.json exists
    if [ ! -f "$app_dir/package.json" ]; then
        log "Error: package.json not found in $app_dir"
        return 1
    fi

    # Navigate to app directory
    cd "$app_dir"

    # Install dependencies if node_modules doesn't exist
    if [ ! -d "node_modules" ]; then
        log "Installing dependencies for $app_name..."
        npm install
        if [ $? -ne 0 ]; then
            log "Error: Failed to install dependencies for $app_name"
            return 1
        fi
        log "Dependencies installed successfully for $app_name"
    fi

    # Remove dist directory if it exists
    if [ -d "dist" ]; then
        log "Removing existing dist directory for $app_name..."
        rm -rf dist
    fi

    # Build the application
    log "Running build command for $app_name..."
    npm run build
    if [ $? -ne 0 ]; then
        log "Error: Failed to build $app_name"
        return 1
    fi

    # Check if dist directory was created
    if [ ! -d "dist" ]; then
        log "Error: dist directory not created after building $app_name"
        return 1
    fi

    log "$app_name built successfully"
    
    # Return to original directory
    cd - > /dev/null
    return 0
}

# Main script execution
log "Starting Svelte applications build process"

# Build mini-app
build_svelte_app "mini-app" "Telegram Mini App"
mini_app_result=$?

# Build admin-panel
build_svelte_app "admin-panel" "Admin Panel"
admin_panel_result=$?

# Check results
if [ $mini_app_result -eq 0 ] && [ $admin_panel_result -eq 0 ]; then
    log "All Svelte applications built successfully"
    exit 0
else
    log "Error: Some applications failed to build"
    exit 1
fi