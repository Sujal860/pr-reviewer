# Demo video (about 2 minutes)

1. 15s: the problem. AI reviewers post many guesses.
2. 20s: the idea. No failing test, no comment.
3. 45s: open a PR with a seeded bug; show the run and the comment.
4. 20s: open a PR with a pure refactor; show that it stays quiet.
5. 20s: show the evaluation numbers and one limitation.

# Example pull requests (start from a file `shop.py` on main)

    def is_adult(age):
        return age >= 18

- Bug: change `>=` to `>`.
- Correct change: `return not age < 18`.
