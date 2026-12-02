[Unit]
Description=$description
After=network.target mariadb.service

[Service]
Type=simple
User=$user
WorkingDirectory=$work_dir
Environment="PATH=$work_dir/.venv/bin:/usr/local/bin:/usr/bin:/bin"
Environment="NO_PROXY=$no_proxy"
Environment="no_proxy=$no_proxy"
ExecStart=$work_dir/.venv/bin/python $work_dir/main.py
Restart=always
RestartSec=5
TimeoutStopSec=5

[Install]
WantedBy=multi-user.target
