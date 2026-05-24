import urllib.request
import json
import os
import time

API_KEY = "75fa0b41d4006a9613ce2e2fb5d3472917464c84"
os.makedirs("preload_docs", exist_ok=True)

searches = [
    "contract breach damages",
    "non disclosure agreement",
    "employment termination",
    "property lease dispute",
    "intellectual property infringement",
]

count = 0
for query in searches:
    try:
        q = query.replace(" ", "+")
        url = "https://api.indiankanoon.org/search/?formInput=" + q + "&pagenum=0"
        req = urllib.request.Request(url, headers={"Authorization": "Token " + API_KEY})
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read())

        for doc in data.get("docs", [])[:5]:
            tid = doc.get("tid")
            if not tid:
                continue
            try:
                doc_url = "https://api.indiankanoon.org/doc/" + str(tid) + "/"
                doc_req = urllib.request.Request(doc_url, headers={"Authorization": "Token " + API_KEY})
                with urllib.request.urlopen(doc_req) as doc_resp:
                    doc_data = json.loads(doc_resp.read())

                title = doc_data.get("title", "doc_" + str(tid)).replace("/", "_")[:60]
                text  = doc_data.get("doc", "")

                filename = "preload_docs/ik_" + str(tid) + "_" + title + ".txt"
                with open(filename, "w", encoding="utf-8") as f:
                    f.write("TITLE: "  + doc_data.get("title", "")       + "\n")
                    f.write("COURT: "  + doc_data.get("docsource", "")   + "\n")
                    f.write("DATE: "   + doc_data.get("publishdate", "") + "\n\n")
                    f.write(text)

                count += 1
                print("Saved: " + title)
                time.sleep(0.5)

            except Exception as e:
                print("Failed doc " + str(tid) + ": " + str(e))

    except Exception as e:
        print("Search failed for [" + query + "]: " + str(e))

print("Done! " + str(count) + " documents saved to preload_docs/")
