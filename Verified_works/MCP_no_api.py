from __future__ import annotations

import requests
from bs4 import BeautifulSoup
from typing import Dict, List
from urllib.parse import urljoin, urlparse

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

NGROK_HOST = "https://angele-illuminating-retractively.ngrok-free.dev"

mcp = FastMCP(
    "Webpage Scraper Tools",
    json_response=True,
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=False
    ),
)


def clean_text(soup: BeautifulSoup) -> str:
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()

    return soup.get_text(separator=" ", strip=True)


def extract_links(soup: BeautifulSoup, base_url: str) -> List[Dict]:
    links = []

    for a in soup.find_all("a", href=True):
        href = urljoin(base_url, a["href"])
        text = a.get_text(strip=True)

        links.append({
            "text": text,
            "url": href,
        })

    return links[:50]


@mcp.tool()
def fetch_webpage(url: str) -> Dict:
    """
    Fetch a webpage and return title, text, links, and metadata.
    """
    try:
        headers = {
            "User-Agent": "UKAEA-MCP-Webpage-Scraper/1.0"
        }

        response = requests.get(
            url,
            headers=headers,
            timeout=15,
            allow_redirects=True,
        )

        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        title = (
            soup.title.string.strip()
            if soup.title and soup.title.string
            else "No title"
        )

        text = clean_text(soup)

        return {
            "input_url": url,
            "final_url": response.url,
            "status_code": response.status_code,
            "domain": urlparse(response.url).netloc,
            "title": title,
            "content": text[:5000],
            "links": extract_links(soup, response.url),
            "content_length": len(text),
        }

    except Exception as e:
        return {
            "error": str(e),
            "url": url,
        }


@mcp.tool()
def fetch_page_summary(url: str) -> Dict:
    """
    Fetch a webpage and return a shorter summary-style response.
    """
    result = fetch_webpage(url)

    if "error" in result:
        return result

    return {
        "url": result["final_url"],
        "title": result["title"],
        "preview": result["content"][:1000],
        "link_count": len(result["links"]),
    }


if __name__ == "__main__":
    mcp.run(transport="streamable-http")