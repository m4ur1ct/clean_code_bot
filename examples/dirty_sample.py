# Example of messy code: globals, long function, no docstrings.

# Global mutable state (code smell)
CACHE = {}
user_score = 0


def do_everything(data, flag, extra=None, another=None):
    global user_score
    if not data:
        return None
    key = str(data.get("id", ""))
    if key in CACHE:
        user_score += 1
        return CACHE[key]
    result = []
    for item in data.get("items", []):
        if flag:
            if item > 10:
                result.append(item * 2)
            else:
                result.append(item + 1)
        else:
            if another and item < 0:
                continue
            result.append(item)
    total = 0
    for r in result:
        total += r
    if extra:
        total += int(extra)
    CACHE[key] = total
    user_score += 5
    return total


def main():
    print(do_everything({"id": "a", "items": [1, 2, 15]}, True))
    print(do_everything({"id": "a", "items": [1, 2, 15]}, True))


if __name__ == "__main__":
    main()
