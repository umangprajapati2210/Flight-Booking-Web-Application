#!/bin/bash

# ISO Generation Script for Flight Booking Application
# This script helps create various types of ISO files

set -e

ISO_OUTPUT_DIR="/app/iso_output"
ISO_SOURCE_DIR="/app/iso_source"
APP_NAME="Flight-Booking-Web-Application"
VERSION="1.0.0"

# Create output directories
mkdir -p "$ISO_OUTPUT_DIR"
mkdir -p "$ISO_SOURCE_DIR"

# Function to create simple data ISO
create_data_iso() {
    local iso_name="$1"
    local source_path="$2"
    
    echo "Creating data ISO: $iso_name"
    
    if [ ! -d "$source_path" ]; then
        mkdir -p "$source_path"
    fi
    
    # Create ISO from source directory
    mkisofs -o "${ISO_OUTPUT_DIR}/${iso_name}.iso" "$source_path"
    echo "✓ ISO created: ${ISO_OUTPUT_DIR}/${iso_name}.iso"
}

# Function to create bootable ISO with GRUB (Linux)
create_bootable_iso() {
    local iso_name="$1"
    local boot_dir="$2"
    
    echo "Creating bootable ISO: $iso_name"
    
    if [ ! -d "$boot_dir" ]; then
        mkdir -p "$boot_dir"
    fi
    
    # Create grub.cfg
    mkdir -p "${boot_dir}/boot/grub"
    cat > "${boot_dir}/boot/grub/grub.cfg" << 'EOF'
set default="0"
set timeout=5

menuentry "Flight Booking App" {
    echo "Booting Flight Booking Application..."
}
EOF
    
    # Create bootable ISO
    grub-mkrescue -o "${ISO_OUTPUT_DIR}/${iso_name}.iso" "$boot_dir" 2>/dev/null || \
    xorriso -as mkisofs -o "${ISO_OUTPUT_DIR}/${iso_name}.iso" -b boot/grub/i386-pc/eltorito.img \
            -c boot/grub/boot.cat -no-emul-boot -boot-load-size 4 -boot-info-table "$boot_dir"
    
    echo "✓ Bootable ISO created: ${ISO_OUTPUT_DIR}/${iso_name}.iso"
}

# Function to create application distribution ISO
create_app_iso() {
    echo "Creating application distribution ISO"
    
    # Create app directory structure
    local app_dir="${ISO_SOURCE_DIR}/flight-booking-app"
    mkdir -p "$app_dir"
    
    # Copy application files
    cp -r /app/booking "$app_dir/" 2>/dev/null || true
    cp -r /app/users "$app_dir/" 2>/dev/null || true
    cp -r /app/flightbooking "$app_dir/" 2>/dev/null || true
    cp /app/manage.py "$app_dir/" 2>/dev/null || true
    cp /app/requirement.txt "$app_dir/" 2>/dev/null || true
    cp /app/README.md "$app_dir/" 2>/dev/null || true
    cp /app/.env.example "$app_dir/" 2>/dev/null || true
    cp /app/Dockerfile "$app_dir/" 2>/dev/null || true
    cp /app/docker-compose.yml "$app_dir/" 2>/dev/null || true
    
    # Create README for the ISO
    cat > "$app_dir/ISO_README.txt" << EOF
Flight Booking Web Application - Version ${VERSION}

This ISO contains the source code for the Flight Booking Web Application.

REQUIREMENTS:
- Docker and Docker Compose installed
- Python 3.11+ (for local development)
- 2GB free disk space

QUICK START:
1. Extract this ISO contents
2. Navigate to the directory
3. Copy .env.example to .env and fill in your credentials
4. Run: docker-compose up -d
5. Access the app at http://localhost:8000

For detailed information, see README.md

Homepage: https://github.com/umangprajapati2210/Flight-Booking-Web-Application
EOF
    
    # Create ISO
    mkisofs -o "${ISO_OUTPUT_DIR}/${APP_NAME}-${VERSION}.iso" "$app_dir"
    echo "✓ Application ISO created: ${ISO_OUTPUT_DIR}/${APP_NAME}-${VERSION}.iso"
}

# Function to create hybrid ISO (bootable on USB and CD)
create_hybrid_iso() {
    local iso_name="$1"
    
    echo "Creating hybrid ISO: $iso_name"
    
    if [ ! -f "${ISO_OUTPUT_DIR}/${iso_name}.iso" ]; then
        echo "Error: ISO file not found: ${ISO_OUTPUT_DIR}/${iso_name}.iso"
        return 1
    fi
    
    # Make ISO hybrid (if isohybrid is available)
    if command -v isohybrid &> /dev/null; then
        isohybrid "${ISO_OUTPUT_DIR}/${iso_name}.iso"
        echo "✓ Hybrid ISO created: ${ISO_OUTPUT_DIR}/${iso_name}.iso"
    else
        echo "⚠ isohybrid not available - skipping hybrid configuration"
    fi
}

# Function to show help
show_help() {
    cat << EOF
Flight Booking ISO Generator

Usage: $0 [COMMAND] [OPTIONS]

Commands:
    data [name]           Create a simple data ISO from a directory
    app                   Create application distribution ISO
    bootable [name]       Create a bootable ISO with GRUB
    hybrid [name]         Convert ISO to hybrid format (bootable on USB)
    list                  List all generated ISOs
    clean                 Remove all generated ISOs
    help                  Show this help message

Examples:
    $0 app                              # Create application ISO
    $0 data my-data                     # Create data ISO named 'my-data'
    $0 bootable flight-booking-boot     # Create bootable ISO
    $0 list                             # List all ISOs

ISO Output Directory: $ISO_OUTPUT_DIR

EOF
}

# Function to list ISOs
list_isos() {
    echo "Generated ISO files in $ISO_OUTPUT_DIR:"
    if [ -d "$ISO_OUTPUT_DIR" ] && [ -n "$(ls -A "$ISO_OUTPUT_DIR" 2>/dev/null)" ]; then
        ls -lh "$ISO_OUTPUT_DIR"/*.iso 2>/dev/null || echo "No ISO files found"
    else
        echo "No ISO files found"
    fi
}

# Function to clean ISOs
clean_isos() {
    echo "Removing all ISO files..."
    rm -f "$ISO_OUTPUT_DIR"/*.iso
    rm -rf "$ISO_SOURCE_DIR"
    echo "✓ Cleaned"
}

# Main script logic
case "${1:-help}" in
    data)
        create_data_iso "${2:-data-iso}" "${ISO_SOURCE_DIR}/data"
        ;;
    app)
        create_app_iso
        ;;
    bootable)
        create_bootable_iso "${2:-flight-booking-boot}" "${ISO_SOURCE_DIR}/boot"
        ;;
    hybrid)
        create_hybrid_iso "${2:-flight-booking-hybrid}"
        ;;
    list)
        list_isos
        ;;
    clean)
        clean_isos
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        echo "Unknown command: $1"
        show_help
        exit 1
        ;;
esac
