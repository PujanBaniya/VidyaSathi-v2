
from PIL import Image

from backend.app.visual.visual_retriever import retrieve_visuals


def main():
    documents = [
        {
            "metadata": {
                "source": "chapter1_ext.pdf",
                "source_path": "Computer Network/chapter1_ext.pdf",
                "page": 31,
                "subject": "Computer Network",
            },
            "content": "OSI Reference Model and its seven layers.",
        }
    ]

    visuals = retrieve_visuals(documents)

    print("\nVISUAL IMAGE VALIDATION")
    print("=" * 50)

    print("Number of visuals:", len(visuals))

    for visual in visuals:
        image_path = visual["image_path"]

        print("\nImage ID:", visual["image_id"])
        print("Source:", visual["source"])
        print("Page:", visual["page"])
        print("Image exists:", Image.open(image_path).verify() is None)

        with Image.open(image_path) as image:
            print("Image format:", image.format)
            print("Image dimensions:", image.size)


if __name__ == "__main__":
    main()
