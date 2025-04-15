{pkgs}: {
  deps = [
    pkgs.awscli2
    pkgs.libxcrypt
    pkgs.postgresql
    pkgs.openssl
  ];
}
