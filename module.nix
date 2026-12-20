# NixOS module: the guitar practice page. See README.md for what it does and how the parts fit together.
{ config, lib, pkgs, ... }:

let
  cfg = config.services.guitar-practice;
  root = cfg.dataDir;
  stemsState = "/var/lib/guitar-stems";

  npm = name: url: hash: { inherit name; src = pkgs.fetchurl { inherit url hash; }; };
  libs = [
    (npm "alphatab" "https://registry.npmjs.org/@coderline/alphatab/-/alphatab-1.9.0.tgz" "sha256-6em3lfmAP9ps8AwObIy0EsbhAz+3l5/BvEDB4ezMrzU=")
    (npm "chordsheetjs" "https://registry.npmjs.org/chordsheetjs/-/chordsheetjs-18.0.0.tgz" "sha256-B3ksQnpoTz+FHkHBUY3OYbH7XSA6FlfX/57sXcHSI2c=")
    (npm "chordsdb" "https://registry.npmjs.org/@tombatossals/chords-db/-/chords-db-0.5.1.tgz" "sha256-Ess9SeTfiC4qfrISMhqWGw5uFXbTRC7a5SvIQzE2tnQ=")
    (npm "font" "https://registry.npmjs.org/@fontsource/atkinson-hyperlegible/-/atkinson-hyperlegible-5.3.0.tgz" "sha256-bCIYbQX1VeHr9YQx7ywVREXmS3YOOBxIOlagoMXcLUM=")
  ];

  site = pkgs.runCommand "guitar-site" { } ''
    ${lib.concatMapStrings (l: ''
      mkdir -p "$TMPDIR/${l.name}"
      tar xzf ${l.src} -C "$TMPDIR/${l.name}" --strip-components=1
    '') libs}
    mkdir -p $out/vendor/alphatab/soundfont $out/vendor/font
    cp ${./web/index.html} $out/index.html
    cp ${./web/releases.md} $out/releases.md
    cp $TMPDIR/alphatab/dist/*.js $TMPDIR/alphatab/dist/*.mjs $out/vendor/alphatab/
    cp -r $TMPDIR/alphatab/dist/font $out/vendor/alphatab/font
    # GeneralUser GS: real guitar samples; alphaTab's bundled sonivox.sf2 sounds like a synth.
    cp ${pkgs.soundfont-generaluser-gs}/share/soundfonts/GeneralUser-GS.sf2 $out/vendor/alphatab/soundfont/
    # The chord ▶ sound: every guitar note played through the same soundfont, one file the page slices up.
    # +10 dB because the soundfont renders a single note at a -17 dB peak.
    export HOME=$TMPDIR
    ${pkgs.python3}/bin/python3 -I ${./notes_midi.py} $TMPDIR/notes.mid
    ${pkgs.fluidsynth}/bin/fluidsynth -ni -q -g 0.8 -r 44100 -F $TMPDIR/notes.wav ${pkgs.soundfont-generaluser-gs}/share/soundfonts/GeneralUser-GS.sf2 $TMPDIR/notes.mid
    ${pkgs.ffmpeg-headless}/bin/ffmpeg -loglevel error -i $TMPDIR/notes.wav -ac 1 -af volume=10dB -c:a libopus -b:a 64k $out/vendor/guitar-notes.ogg
    cp $TMPDIR/chordsheetjs/lib/bundle.min.js $out/vendor/chordsheet.min.js
    cp $TMPDIR/chordsdb/lib/guitar.json $out/vendor/chords-guitar.json
    cp $TMPDIR/font/files/atkinson-hyperlegible-latin-400-normal.woff2 $out/vendor/font/atkinson-400.woff2
    cp $TMPDIR/font/files/atkinson-hyperlegible-latin-700-normal.woff2 $out/vendor/font/atkinson-700.woff2
  '';

  stems = pkgs.writeShellApplication {
    name = "guitar-stems";
    runtimeInputs = with pkgs; [ docker ffmpeg-headless coreutils gawk gnused ];
    runtimeEnv = {
      GUITAR_ROOT = root;
      GUITAR_USER = cfg.user;
      STEMS_STATE = stemsState;
      DEMUCS_LOCK = "${./demucs-requirements.txt}";
      CHORDS_LOCK = "${./chords-requirements.txt}";
      CHORDS_SCRIPT = "${./chords.py}";
    };
    text = builtins.readFile ./stems.sh;
  };

  # WebDAV PUT for one place under /library/. Files are written group-writable for cfg.group.
  davPut = path: {
    alias = "${root}/${path}";
    extraConfig = ''
      dav_methods PUT;
      create_full_put_path on;
      dav_access user:rw group:rw all:r;
      client_max_body_size 300m;
      client_body_temp_path ${root}/.upload;
      autoindex on;
      autoindex_format json;
      limit_except GET HEAD PUT { deny all; }
    '';
  };
in
{
  options.services.guitar-practice = {
    enable = lib.mkEnableOption "the guitar practice page";
    port = lib.mkOption { type = lib.types.port; default = 8070; description = "Port nginx serves the page on."; };
    importPort = lib.mkOption { type = lib.types.port; default = 8071; description = "Localhost port of the chord import service."; };
    dataDir = lib.mkOption { type = lib.types.str; default = "/var/lib/guitar"; description = "Songs, the splitter's inbox and failed/, practice.json."; };
    user = lib.mkOption { type = lib.types.str; description = "Owner of the song files; the splitter's container runs as this user."; };
    group = lib.mkOption { type = lib.types.str; description = "Group of the song files; nginx joins it so the page can save."; };
    openFirewallOn = lib.mkOption { type = lib.types.listOf lib.types.str; default = [ ]; description = "Interfaces to open the port on (localhost needs none)."; };
    musicDir = lib.mkOption {
      type = lib.types.nullOr lib.types.str;
      default = null;
      description = "A music library. When set, a song without a backing track offers matching files from it. Read-only.";
    };
  };

  config = lib.mkIf cfg.enable {
    services.nginx = {
      enable = true;
      virtualHosts.guitar-practice = {
        listen = [{ addr = "0.0.0.0"; inherit (cfg) port; }];
        root = site;
        locations = {
          "/library/" = {
            alias = "${root}/";
            extraConfig = ''
              autoindex on;
              autoindex_format json;
              limit_except GET HEAD { deny all; }
            '';
          };
          "/library/songs/" = davPut "songs/";
          "/library/inbox/" = davPut "inbox/";
          "= /library/practice.json" = davPut "practice.json";
          "= /import" = {
            proxyPass = "http://127.0.0.1:${toString cfg.importPort}";
            extraConfig = "proxy_read_timeout 30s;";
          };
          "= /lyrics" = {
            proxyPass = "http://127.0.0.1:${toString cfg.importPort}";
            extraConfig = "proxy_read_timeout 30s;";
          };
          "= /versions" = {
            proxyPass = "http://127.0.0.1:${toString cfg.importPort}";
            extraConfig = "proxy_read_timeout 30s;";
          };
        } // lib.optionalAttrs (cfg.musicDir != null) {
          "= /music-search".proxyPass = "http://127.0.0.1:${toString cfg.importPort}";
          "/music/" = {
            alias = "${cfg.musicDir}/";
            extraConfig = "limit_except GET HEAD { deny all; }";
          };
        };
      };
    };
    # nginx runs with ProtectSystem=strict; the page saves into the library.
    systemd.services.nginx.serviceConfig.ReadWritePaths = [ root ];
    users.users.nginx.extraGroups = [ cfg.group ];

    systemd.tmpfiles.rules = [
      "d ${root} 2770 ${cfg.user} ${cfg.group} -"
      "d ${root}/songs 2775 ${cfg.user} ${cfg.group} -"
      "d ${root}/inbox 2775 ${cfg.user} ${cfg.group} -"
      "d ${root}/failed 2775 ${cfg.user} ${cfg.group} -"
      "d ${root}/.upload 0700 nginx nginx -"
      "d ${stemsState} 0755 ${cfg.user} ${cfg.group} -"
    ];

    systemd.paths.guitar-stems = {
      description = "Split new guitar backing tracks when audio lands in the inbox";
      wantedBy = [ "paths.target" ];
      pathConfig.DirectoryNotEmpty = "${root}/inbox";
    };
    systemd.services.guitar-stems = {
      description = "Split guitar backing tracks with Demucs";
      after = [ "docker.service" ];
      requires = [ "docker.service" ];
      serviceConfig = {
        Type = "oneshot";
        ExecStart = "${stems}/bin/guitar-stems";
      };
    };

    systemd.services.guitar-import = {
      description = "Chord sheet import for the guitar practice page";
      wantedBy = [ "multi-user.target" ];
      after = [ "network-online.target" ];
      wants = [ "network-online.target" ];
      environment = { GUITAR_IMPORT_PORT = toString cfg.importPort; PYTHONUNBUFFERED = "1"; }
        // lib.optionalAttrs (cfg.musicDir != null) { GUITAR_MUSIC_DIR = cfg.musicDir; };
      # The group: a DynamicUser is in none, and the music library is closed to other users.
      serviceConfig = {
        ExecStart = "${pkgs.python3}/bin/python3 ${./import_server.py}";
        DynamicUser = true;
        SupplementaryGroups = [ cfg.group ];
        Restart = "always";
        RestartSec = 3;
        # It only fetches a few chord sites and answers on localhost.
        NoNewPrivileges = true;
        ProtectSystem = "strict";
        ProtectHome = true;
        PrivateTmp = true;
        PrivateDevices = true;
        ProtectKernelTunables = true;
        ProtectKernelModules = true;
        ProtectControlGroups = true;
        RestrictAddressFamilies = [ "AF_INET" "AF_INET6" "AF_UNIX" ]; # AF_UNIX: DNS goes through nscd
        RestrictNamespaces = true;
        LockPersonality = true;
        MemoryDenyWriteExecute = true;
        RestrictRealtime = true;
        SystemCallArchitectures = "native";
      };
    };

    networking.firewall.interfaces = lib.genAttrs cfg.openFirewallOn (_: { allowedTCPPorts = [ cfg.port ]; });
  };
}
