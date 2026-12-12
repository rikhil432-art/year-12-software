

# 1. Check where I am and what tools are installed
pwd
ls -la
python --version
sqlite3 --version

# 2. Install Flask from requirements.txt
python -m pip install -r requirements.txt

# 3. Create every folder listed in folders.txt using a Bash loop
#    (-p means "don't error if it already exists, and make parents")
while IFS= read -r folder; do
    mkdir -p "$folder"
    echo "Created folder: $folder"
done < folders.txt

# 4. Create empty starter files with touch (skips files that exist)
for file in database/my_queries.sql database/data_source.db database_manager.py \
            static/css/style.css static/js/app.js static/manifest.json \
            static/serviceworker.js templates/layout.html templates/index.html
do
    touch "$file"
done

# 5. Build the database from the SQL script and check it worked
sqlite3 database/data_source.db < database/my_queries.sql
sqlite3 database/data_source.db ".tables"
sqlite3 database/data_source.db "SELECT COUNT(*) FROM games;"
sqlite3 database/data_source.db "SELECT COUNT(*) FROM platforms;"

# 6. Show the finished structure
find . -path ./.git -prune -o -type f -print | sort
