# ISO Generation Guide for Flight Booking Application

## Overview

This guide explains how to create ISO files using Docker for the Flight Booking Web Application. ISO files are useful for:
- Distributing the application as a standalone package
- Creating bootable installations
- Archiving project releases
- Creating installable media

## Prerequisites

- Docker and Docker Compose installed
- Sufficient disk space (~500MB per ISO)
- Basic understanding of ISO file formats

## Quick Start

### 1. Build the ISO Generator Image

```bash
# Build the ISO generator image
docker-compose -f docker-compose.iso.yml build iso-generator
```

### 2. Run the ISO Generator

```bash
# Run the ISO generator service interactively
docker-compose -f docker-compose.iso.yml run iso-generator /bin/bash
```

### 3. Generate ISO Files

Inside the Docker container, use the generate-iso.sh script:

```bash
# Make script executable (first time)
chmod +x /app/scripts/generate-iso.sh

# Create application distribution ISO
/app/scripts/generate-iso.sh app

# Create a simple data ISO
/app/scripts/generate-iso.sh data my-data

# Create a bootable ISO
/app/scripts/generate-iso.sh bootable flight-booking-boot

# Create a hybrid ISO (bootable on USB and CD)
/app/scripts/generate-iso.sh hybrid my-iso

# List all generated ISOs
/app/scripts/generate-iso.sh list

# Clean all generated ISOs
/app/scripts/generate-iso.sh clean

# Show help
/app/scripts/generate-iso.sh help
```

## ISO Types Explained

### 1. Application Distribution ISO
```bash
/app/scripts/generate-iso.sh app
```

Creates: `flight-booking-web-application-1.0.0.iso`

Contents:
- Source code (booking, users, flightbooking modules)
- Configuration files (manage.py, requirement.txt)
- Docker configuration (Dockerfile, docker-compose.yml)
- Documentation (README.md, ISO_README.txt)
- Environment template (.env.example)

**Use case:** Distribute the application to customers or team members

### 2. Data ISO
```bash
/app/scripts/generate-iso.sh data my-data-backup
```

Creates: `my-data-backup.iso`

Contents:
- Custom data from the iso_source directory

**Use case:** Backup important files, archive project data

### 3. Bootable ISO
```bash
/app/scripts/generate-iso.sh bootable flight-booking-boot
```

Creates: `flight-booking-boot.iso`

Contents:
- GRUB bootloader
- Custom boot configuration

**Use case:** Create live environment or installation media

### 4. Hybrid ISO
```bash
/app/scripts/generate-iso.sh hybrid my-iso
```

Converts existing ISO to hybrid format (bootable on USB drives and CDs)

**Use case:** Create portable, bootable USB installation media

## Directory Structure

```
project/
├── iso_output/              # Generated ISO files (created automatically)
│   ├── flight-booking-web-application-1.0.0.iso
│   ├── my-data.iso
│   └── ...
├── iso_source/              # ISO content sources (created automatically)
│   ├── flight-booking-app/
│   ├── data/
│   └── boot/
├── scripts/
│   └── generate-iso.sh      # ISO generation script
├── Dockerfile
├── Dockerfile.iso           # ISO-enabled Dockerfile
└── docker-compose.iso.yml   # ISO Docker Compose file
```

## Using Generated ISOs

### Mount ISO on Linux
```bash
# Create mount point
sudo mkdir -p /mnt/flight-booking

# Mount the ISO
sudo mount -o loop iso_output/flight-booking-web-application-1.0.0.iso /mnt/flight-booking

# Access files
ls /mnt/flight-booking

# Unmount
sudo umount /mnt/flight-booking
```

### Mount ISO on Windows
```powershell
# Right-click on ISO file → Mount
# Or use PowerShell:
Mount-DiskImage -ImagePath "C:\path\to\flight-booking-web-application-1.0.0.iso"
```

### Create Bootable USB (Linux)
```bash
# Write ISO to USB drive
sudo dd if=iso_output/flight-booking-boot.iso of=/dev/sdX bs=4M status=progress
# Replace /dev/sdX with your USB drive identifier
```

### Create Bootable USB (Windows)
1. Download Rufus (https://rufus.ie/)
2. Select the ISO file
3. Select USB drive
4. Click "Start"

## Docker Commands

### Using docker-compose.iso.yml

```bash
# Build the image
docker-compose -f docker-compose.iso.yml build iso-generator

# Run interactively
docker-compose -f docker-compose.iso.yml run iso-generator /bin/bash

# Run a specific command
docker-compose -f docker-compose.iso.yml run iso-generator \
  /app/scripts/generate-iso.sh app

# Start the service
docker-compose -f docker-compose.iso.yml up iso-generator

# Stop the service
docker-compose -f docker-compose.iso.yml down
```

### Using docker build/run directly

```bash
# Build image
docker build -f Dockerfile.iso -t flight-booking-iso:latest .

# Run container with volume mounting
docker run -it \
  -v $(pwd)/iso_output:/app/iso_output \
  -v $(pwd)/iso_source:/app/iso_source \
  flight-booking-iso:latest \
  /bin/bash
```

## Creating Custom ISO Content

### Add Files to ISO

1. Place files in `iso_source/` directory:
```bash
mkdir -p iso_source/my-files
cp your-files/* iso_source/my-files/
```

2. Generate ISO:
```bash
docker-compose -f docker-compose.iso.yml run iso-generator \
  /app/scripts/generate-iso.sh data my-files
```

### Create Custom Application Distribution

Modify `docker-compose.iso.yml` or the generate-iso.sh script to include additional files in the application ISO.

## Troubleshooting

### ISO Creation Fails
```bash
# Check available disk space
df -h iso_output/

# Check permissions
ls -la iso_source/

# View Docker logs
docker-compose -f docker-compose.iso.yml logs iso-generator
```

### Permission Denied Error
```bash
# Fix script permissions
chmod +x /app/scripts/generate-iso.sh

# Inside container, run with sudo if needed
```

### Cannot Mount ISO
```bash
# Verify ISO integrity
file iso_output/*.iso

# Check with isoinfo
isoinfo -l -i iso_output/flight-booking-web-application-1.0.0.iso
```

## Releasing as ISO

### For Distribution

1. Create application ISO:
```bash
docker-compose -f docker-compose.iso.yml run iso-generator \
  /app/scripts/generate-iso.sh app
```

2. Verify contents:
```bash
isoinfo -l -i iso_output/flight-booking-web-application-*.iso
```

3. Create checksum for integrity verification:
```bash
cd iso_output
sha256sum *.iso > SHA256SUMS
```

4. Upload to release platform:
   - GitHub Releases
   - SourceForge
   - Your own file server

## ISO File Specifications

### Default Settings
- **Filesystem:** ISO 9660
- **Rock Ridge Extensions:** Yes (long filenames)
- **Bootloader:** GRUB (for bootable ISOs)
- **Architecture:** x86-64
- **Maximum size:** No limit (can span multiple discs)

### Performance Tips

1. **Faster ISO creation:**
   - Use faster storage (SSD)
   - Reduce ISO size by excluding unnecessary files
   - Use `-quiet` flag with mkisofs

2. **Smaller ISO files:**
   - Exclude .git, .pyc, __pycache__
   - Compress source code if possible
   - Use .dockerignore to exclude files

## Advanced Usage

### Customize Boot Options

Edit the GRUB configuration in generate-iso.sh:

```bash
cat > "${boot_dir}/boot/grub/grub.cfg" << 'EOF'
set default="0"
set timeout=5

menuentry "Flight Booking - Installation" {
    echo "Starting installation..."
    linux /vmlinuz root=/dev/iso ro
    initrd /initrd.img
}
EOF
```

### Sign ISO for Verification

```bash
# Create GPG signature
gpg --detach-sign iso_output/flight-booking-web-application-1.0.0.iso

# Verify signature
gpg --verify iso_output/flight-booking-web-application-1.0.0.iso.sig
```

## Additional Resources

- [mkisofs Documentation](https://linux.die.net/man/8/mkisofs)
- [GRUB Boot Loader](https://www.gnu.org/software/grub/)
- [ISO 9660 Standard](https://en.wikipedia.org/wiki/ISO_9660)
- [Docker Documentation](https://docs.docker.com/)

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review Docker logs
3. Check ISO integrity with `isoinfo`
4. Create an issue on the GitHub repository
