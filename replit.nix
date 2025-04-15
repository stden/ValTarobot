{pkgs}: {
  deps = [
    pkgs.zip
    pkgs.awscli2
    pkgs.libxcrypt
    pkgs.postgresql
    pkgs.openssl
  ];
}
