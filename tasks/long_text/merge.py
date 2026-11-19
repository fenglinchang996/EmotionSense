from tasks.processing import merge_annotations as merge_sources

from .common import FULL_PATH, SOURCES_DIR, load_config


def merge_annotations() -> int:
    config = load_config()
    return merge_sources(SOURCES_DIR, config["data"]["datasets"], FULL_PATH)


def main() -> None:
    count = merge_annotations()
    print(f"Merged {count} records into {FULL_PATH}")


if __name__ == "__main__":
    main()
