output "db_host" {
  value = aiven_pg.postgres.service_host
}

output "db_port" {
  value = aiven_pg.postgres.service_port
}

output "db_user" {
  value = aiven_pg.postgres.service_username
}

output "db_password" {
  value     = aiven_pg.postgres.service_password
  sensitive = true
}

output "db_uri" {
  value     = aiven_pg.postgres.service_uri
  sensitive = true
}