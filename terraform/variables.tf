variable "aiven_api_token" {
  type      = string
  sensitive = true
}

variable "aiven_project" {
  type = string
}

variable "service_name" {
  type = string
}

variable "cloud_name" {
  type = string
}

variable "plan" {
  type = string
}

variable "termination_protection" {
  type    = bool
  default = true
}