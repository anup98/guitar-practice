{
  description = "Guitar practice page: chord sheets with diagrams, tabs, backing tracks with the guitar split out, metronome, practice log";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.05";

  outputs = { nixpkgs, ... }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      # Same tarball the module serves; the normalizer test runs against it.
      chordsheet = pkgs.fetchurl {
        url = "https://registry.npmjs.org/chordsheetjs/-/chordsheetjs-18.0.0.tgz";
        hash = "sha256-B3ksQnpoTz+FHkHBUY3OYbH7XSA6FlfX/57sXcHSI2c=";
      };
    in
    {
      nixosModules.default = ./module.nix;

      checks.${system} = {
        import-server = pkgs.runCommand "guitar-import-server-test" { } ''
          ${pkgs.python3}/bin/python3 -I ${./.}/tests/test_import_server.py -v
          touch $out
        '';
        normalize = pkgs.runCommand "guitar-normalize-test" { } ''
          tar xzf ${chordsheet} package/lib/bundle.min.js
          ${pkgs.nodejs}/bin/node ${./tests/normalize.test.js} ${./web/index.html} package/lib/bundle.min.js
          touch $out
        '';
        releases = pkgs.runCommand "guitar-releases-test" { } ''
          ${pkgs.nodejs}/bin/node ${./tests/releases.test.js} ${./web/releases.md}
          touch $out
        '';
        stems-shellcheck = pkgs.runCommand "guitar-stems-shellcheck" { } ''
          ${pkgs.shellcheck}/bin/shellcheck --shell=bash ${./stems.sh}
          touch $out
        '';
        ruff = pkgs.runCommand "guitar-ruff" { } ''
          ${pkgs.ruff}/bin/ruff check --no-cache ${./.}
          touch $out
        '';
      };
    };
}
