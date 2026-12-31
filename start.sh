set -eu
if [ -z "${DATABASE_URL:-}" ]; then
  PATH="$(pg_config --bindir):$PATH"
  export PATH
  mkdir -p "$HOME/socket"
  if [ ! -f "$HOME/pg/PG_VERSION" ]; then
    initdb -D "$HOME/pg" --auth-local=trust --auth-host=reject
  fi
  pg_ctl -D "$HOME/pg" -o "-k $HOME/socket -c listen_addresses=''" -w start
  export DATABASE_URL="dbname=postgres host=$HOME/socket"
fi
python pipeline.py || echo 'Initial sync unavailable, retry from dashboard'
exec streamlit run dashboard.py --server.port 7860 --server.address 0.0.0.0 --server.headless true --browser.gatherUsageStats false
