terraform {
  backend "s3" {
    bucket       = "cdebite-tfstate-2f888181b8eb75349f32f5ab17"
    key          = "bootstrap/terraform.tfstate"
    region       = "eu-central-1"
    encrypt      = true
    use_lockfile = true
  }
}
