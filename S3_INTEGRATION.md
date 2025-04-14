# S3 Integration for Image Storage

This document provides information about the S3 integration for storing Tarot card images in the ValTarobot project.

## Overview

The project now supports storing Tarot card images in AWS S3, which provides several benefits:
- Improved scalability and reliability for image storage
- Better performance through CDN capabilities
- Centralized storage that works across different deployment environments
- Separation of concerns between application data and media files

## Configuration

### Environment Variables

To use S3 for image storage, you need to configure the following environment variables:

```
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key
AWS_REGION=your_aws_region (e.g., eu-north-1)
S3_BUCKET_NAME=your_bucket_name (default: valtarobot-images-{ENVIRONMENT})
USE_S3_FOR_IMAGES=True
```

You can add these to your `.env` file or set them directly in your environment.

### S3 Bucket Setup

The system will attempt to create the S3 bucket automatically if it doesn't exist. However, you may want to create it manually with specific settings:

1. Create an S3 bucket in your AWS account with the name specified in `S3_BUCKET_NAME`
2. Configure the bucket for public read access if you want the images to be publicly accessible
3. Set up CORS configuration if needed
4. Consider setting up a CloudFront distribution for better performance

## Usage

### Admin Interface

The admin interface has been updated to support uploading images directly to S3:

1. Go to the "Карты Таро" (Tarot Cards) section
2. Click "Редактировать" (Edit) on a card
3. In the edit modal, click "Загрузить" (Upload) next to the image URL field
4. Select an image file to upload
5. The image will be uploaded to S3 and the URL will be updated automatically
6. Click "Сохранить" (Save) to save the card with the new image URL

### API Endpoints

A new API endpoint has been added for uploading images to S3:

```
POST /api/upload-card-image
```

Parameters:
- `file`: The image file to upload (multipart/form-data)
- `card_id`: (Optional) The ID of the card to associate with the image

Response:
```json
{
  "success": true,
  "image_url": "https://your-bucket.s3.your-region.amazonaws.com/images/card_123.jpg",
  "card_id": 123
}
```

### Migration Script

A migration script has been provided to move existing card images to S3:

```bash
python migrate_images_to_s3.py
```

Options:
- `--dry-run`: Run in dry-run mode without making any changes

## Implementation Details

### S3 Utilities

The `s3_utils.py` module provides utilities for working with S3:

- `upload_image(file_path, object_name)`: Upload a file to S3
- `upload_fileobj(file_obj, object_name)`: Upload a file-like object to S3
- `delete_image(object_name)`: Delete an image from S3
- `get_image_url(object_name)`: Generate the URL for an object in S3
- `check_s3_connection()`: Check if the S3 connection is working
- `ensure_bucket_exists()`: Ensure that the S3 bucket exists
- `migrate_image_to_s3(image_url)`: Migrate an image from an external URL to S3

### Image URLs

Image URLs in S3 follow this format:
```
https://{S3_BUCKET_NAME}.s3.{AWS_REGION}.amazonaws.com/images/{filename}
```

For card images, the filename is typically `card_{card_id}.{extension}`.

## Recommendations

1. **Enable S3 for Production**: Always use S3 for image storage in production environments for better reliability and scalability.

2. **Backup Strategy**: Regularly backup your S3 bucket or enable versioning to prevent data loss.

3. **Image Optimization**: Consider implementing image optimization to reduce storage costs and improve loading times:
   - Resize images to appropriate dimensions before uploading
   - Compress images to reduce file size
   - Convert images to efficient formats like WebP

4. **Access Control**: Review your S3 bucket policies to ensure appropriate access control:
   - Public read access is needed for images to be visible on the web
   - Write access should be restricted to authenticated users only

5. **CDN Integration**: For high-traffic applications, consider setting up a CloudFront distribution in front of your S3 bucket for better performance.

6. **Monitoring**: Set up monitoring for your S3 bucket to track usage and costs.

## Troubleshooting

### Common Issues

1. **Images not uploading**:
   - Check AWS credentials and permissions
   - Verify that the S3 bucket exists and is accessible
   - Check network connectivity to AWS

2. **Images not displaying**:
   - Verify that the S3 bucket has appropriate public read permissions
   - Check that the image URL is correctly formatted
   - Ensure CORS is properly configured if accessing from different domains

3. **High costs**:
   - Monitor S3 usage and implement lifecycle policies
   - Consider implementing image optimization
   - Use CloudFront for caching to reduce S3 requests

### Logs

Check the application logs for S3-related errors. The S3 utilities log detailed information about operations and errors.

## Future Improvements

Potential future improvements for the S3 integration:

1. Add support for image resizing and optimization
2. Implement image caching for better performance
3. Add support for image galleries and multiple images per card
4. Implement better error handling and retry logic for uploads
5. Add support for other storage providers (Google Cloud Storage, Azure Blob Storage)