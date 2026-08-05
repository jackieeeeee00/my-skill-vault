import os
import subprocess
import json

def get_latest_submissions(repo_url="https://github.com/Jackieji00/neetcode-submissions.git", dest_dir="scratch/neetcode-submissions"):
    if not os.path.exists(dest_dir):
        print(f"Cloning {repo_url} into {dest_dir}...")
        subprocess.run(["git", "clone", repo_url, dest_dir], check=True)
    else:
        print(f"Pulling latest changes in {dest_dir}...")
        subprocess.run(["git", "pull"], cwd=dest_dir, check=True)

    # Scan the Data Structures & Algorithms folder
    base_dir = os.path.join(dest_dir, "Data Structures & Algorithms")
    submissions = []

    if os.path.exists(base_dir):
        for category in os.listdir(base_dir):
            cat_path = os.path.join(base_dir, category)
            if os.path.isdir(cat_path):
                # category is the neetcode slug, e.g., 'duplicate-integer'
                for file in os.listdir(cat_path):
                    if file.endswith(".py") or file.endswith(".cpp") or file.endswith(".java") or file.endswith(".js"):
                        submissions.append({
                            "neetcode_slug": category,
                            "file": file,
                            "path": os.path.join(cat_path, file)
                        })

    print(json.dumps(submissions, indent=2))
    return submissions

if __name__ == "__main__":
    get_latest_submissions()
