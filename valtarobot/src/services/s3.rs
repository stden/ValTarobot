use crate::config::AWSConfig;
use anyhow::Result;
use aws_sdk_s3::{Client, primitives::ByteStream};
use bytes::Bytes;

pub struct S3Service {
    client: Client,
    config: AWSConfig,
}

impl S3Service {
    pub async fn new(config: AWSConfig) -> Result<Self> {
        let aws_config = aws_config::defaults(aws_config::BehaviorVersion::latest())
            .load()
            .await;
        let client = Client::new(&aws_config);

        Ok(Self { client, config })
    }

    pub async fn upload_image(&self, key: &str, data: Bytes) -> Result<String> {
        if !self.config.use_s3_for_images {
            return Err(anyhow::anyhow!("S3 images not enabled"));
        }

        let full_key = format!("{}{}", self.config.s3_images_prefix, key);

        self.client
            .put_object()
            .bucket(&self.config.s3_bucket_name)
            .key(&full_key)
            .body(ByteStream::from(data))
            .send()
            .await?;

        let url = format!(
            "https://{}.s3.amazonaws.com/{}",
            self.config.s3_bucket_name, full_key
        );

        Ok(url)
    }

    pub async fn list_images(&self) -> Result<Vec<String>> {
        if !self.config.use_s3_for_images {
            return Ok(vec![]);
        }

        let response = self
            .client
            .list_objects_v2()
            .bucket(&self.config.s3_bucket_name)
            .prefix(&self.config.s3_images_prefix)
            .send()
            .await?;

        let keys = response
            .contents()
            .iter()
            .filter_map(|obj| obj.key().map(|k| k.to_string()))
            .collect();

        Ok(keys)
    }

    pub async fn ensure_bucket_exists(&self) -> Result<()> {
        if !self.config.use_s3_for_images {
            return Ok(());
        }

        // Try to check if bucket exists
        let result = self
            .client
            .head_bucket()
            .bucket(&self.config.s3_bucket_name)
            .send()
            .await;

        if result.is_err() {
            // Bucket doesn't exist, create it
            self.client
                .create_bucket()
                .bucket(&self.config.s3_bucket_name)
                .send()
                .await?;
        }

        Ok(())
    }
}
