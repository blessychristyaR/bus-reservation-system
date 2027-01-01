variable "region" {
  default = "ap-south-1"
}

variable "instance_type" {
  default = "t3.medium"
}

variable "public_key_path" {
  default = "~/.ssh/id_rsa.pub"
}

variable "my_ip" {
  description = "Your public IP with /32, for example 1.2.3.4/32"
  type        = string
}
