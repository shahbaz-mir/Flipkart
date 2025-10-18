from flask import Flask, render_template, request
from flask_cors import CORS
import requests
from bs4 import BeautifulSoup as bs
import logging
import csv

# Logging setup
logging.basicConfig(filename="scrapper.log", level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')

app = Flask(__name__)
CORS(app)

@app.route("/", methods=['GET'])
def homepage():
    return render_template("index.html")

@app.route("/review", methods=['POST', 'GET'])
def review():
    if request.method == 'POST':
        try:
            # Get search query and prepare Flipkart URL
            searchString = request.form['content'].strip().replace(" ", "+")
            flipkart_url = f"https://www.flipkart.com/search?q={searchString}"

            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/122.0.0.0 Safari/537.36"
                )
            }

            # Fetch Flipkart search results page
            response = requests.get(flipkart_url, headers=headers, timeout=15)
            response.raise_for_status()
            soup = bs(response.text, "html.parser")

            # ✅ Updated product card selector (2025)
            product_cards = soup.find_all("a", {"class": "CGtC98"})
            if not product_cards:
                # Backup selector if layout changes
                product_cards = soup.select("a.s1Q9rs, a._1fQZEK, a.IRpwTa")

            if not product_cards:
                return "No products found — Flipkart layout may have changed."

            # Pick the first product link
            productLink = "https://www.flipkart.com" + product_cards[0].get('href')

            # Fetch product details page
            prodRes = requests.get(productLink, headers=headers, timeout=15)
            prodRes.raise_for_status()
            product_html = bs(prodRes.text, "html.parser")

            # ✅ Updated review container selector (2025)
            comment_boxes = product_html.find_all("div", {"class": "RcXBOT"})
            if not comment_boxes:
                comment_boxes = product_html.select("div._16PBlm, div._27M-vq")

            if not comment_boxes:
                return "No reviews found for this product."

            # Prepare CSV output
            filename = searchString.replace("+", "_") + ".csv"
            with open(filename, "w", newline="", encoding="utf-8") as fw:
                csv_writer = csv.writer(fw)
                csv_writer.writerow(["Product", "Customer Name", "Rating", "Heading", "Comment"])

                reviews = []

                for comment in comment_boxes:
                    # Extract reviewer name
                    name_tag = comment.select_one("p._2NsDsF, p._2sc7ZR._2V5EHH")
                    name = name_tag.text.strip() if name_tag else "No Name"

                    # Extract rating
                    rating_tag = comment.select_one("div.XQDdHH, div._3LWZlK")
                    rating = rating_tag.text.strip() if rating_tag else "No Rating"

                    # Extract heading/title
                    heading_tag = comment.select_one("p.z9E0IG, p._2-N8zT")
                    heading = heading_tag.text.strip() if heading_tag else "No Heading"

                    # Extract actual comment
                    comment_text_tag = comment.select_one("div.ZmyHeo, div.t-ZTKy")
                    if comment_text_tag:
                        # Some comments contain <div><div><span>
                        comment_text = comment_text_tag.get_text(strip=True)
                    else:
                        comment_text = "No Comment"

                    # Write to CSV
                    csv_writer.writerow([searchString, name, rating, heading, comment_text])

                    # Add to template data
                    reviews.append({
                        "Product": searchString,
                        "Name": name,
                        "Rating": rating,
                        "CommentHead": heading,
                        "Comment": comment_text
                    })

            logging.info(f"✅ Scraped {len(reviews)} reviews for {searchString}")
            return render_template("result.html", reviews=reviews)

        except Exception as e:
            logging.error("❌ Error occurred: " + str(e))
            return f"Something went wrong: {str(e)}"

    else:
        return render_template("index.html")

if __name__ == '__main__':
    app.run(port=5001, debug=True)
