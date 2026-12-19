"""20 seeded bugs and 6 behaviour-preserving changes.

probe is only used to check the dataset itself; the model never sees it,
and never sees the case name.
"""


def case(name, is_bug, before, after, probe):
    return {"name": name, "is_bug": is_bug, "before": before, "after": after, "probe": probe}


def f(sig, *lines):
    return f"def {sig}:\n" + "".join(f"    {line}\n" for line in lines)


CASES = [
    case("off_by_one_slice", True, f("last_n(xs, n)", "return xs[len(xs) - n:]"),
         f("last_n(xs, n)", "return xs[len(xs) - n + 1:]"), "last_n([1,2,3], 2)"),
    case("boundary_ge", True, f("is_adult(age)", "return age >= 18"),
         f("is_adult(age)", "return age > 18"), "is_adult(18)"),
    case("empty_average", True, f("average(xs)", "if not xs:", "    return 0.0", "return sum(xs) / len(xs)"),
         f("average(xs)", "return sum(xs) / len(xs)"), "average([])"),
    case("and_or", True, f("can_edit(owner, admin, locked)", "return (owner or admin) and not locked"),
         f("can_edit(owner, admin, locked)", "return owner or admin and not locked"), "can_edit(True, False, True)"),
    case("mutates_input", True, f("add_tag(tags, tag)", "return tags + [tag]"),
         f("add_tag(tags, tag)", "tags.append(tag)", "return tags"), "(lambda t: (add_tag(t, 'b'), t)[1])(['a'])"),
    case("mutable_default", True, f("collect(x, acc=None)", "acc = [] if acc is None else acc", "acc.append(x)", "return acc"),
         f("collect(x, acc=[])", "acc.append(x)", "return acc"), "(collect(1), list(collect(2)))[1]"),
    case("floor_division", True, f("pages(items, size)", "return (items + size - 1) // size"),
         f("pages(items, size)", "return items // size"), "pages(11, 5)"),
    case("discount_order", True, f("total(price, qty, coupon)", "return max(price * qty - coupon, 0)"),
         f("total(price, qty, coupon)", "return max(price - coupon, 0) * qty"), "total(10, 3, 5)"),
    case("lost_strip", True, f("normalize(email)", "return email.strip().lower()"),
         f("normalize(email)", "return email.lower()"), "normalize(' A@B.com ')"),
    case("wrong_default", True, f("get_port(config)", "return config.get('port', 8080)"),
         f("get_port(config)", "return config.get('port', 0)"), "get_port({})"),
    case("truthiness_zero", True, f("timeout(value)", "return 30 if value is None else value"),
         f("timeout(value)", "return value or 30"), "timeout(0)"),
    case("early_return", True, f("all_positive(xs)", "for x in xs:", "    if x <= 0:", "        return False", "return True"),
         f("all_positive(xs)", "for x in xs:", "    return x > 0", "return True"), "all_positive([1, -1])"),
    case("sort_direction", True, f("top(scores, k)", "return sorted(scores, reverse=True)[:k]"),
         f("top(scores, k)", "return sorted(scores)[:k]"), "top([1,5,3], 2)"),
    case("dedupe_order", True, f("unique(xs)", "return list(dict.fromkeys(xs))"),
         f("unique(xs)", "return sorted(set(xs))"), "unique([3,1,3,2])"),
    case("range_end", True, f("sum_to(n)", "return sum(range(1, n + 1))"),
         f("sum_to(n)", "return sum(range(1, n))"), "sum_to(4)"),
    case("swallowed_error", True, f("parse_qty(s)", "n = int(s)", "if n < 0:", "    raise ValueError('negative')", "return n"),
         f("parse_qty(s)", "n = int(s)", "return max(n, 0)"), "parse_qty('-2')"),
    case("modulo_wrap", True, f("next_day(d)", "return (d + 1) % 7"),
         f("next_day(d)", "return d + 1"), "next_day(6)"),
    case("leap_year", True, f("is_leap(y)", "return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)"),
         f("is_leap(y)", "return y % 4 == 0 and y % 100 != 0"), "is_leap(2000)"),
    case("shallow_copy", True, "import copy\n\n\n" + f("clone(grid)", "return copy.deepcopy(grid)"),
         "import copy\n\n\n" + f("clone(grid)", "return copy.copy(grid)"),
         "(lambda g: (clone(g)[0].append(9), g)[1])([[1]])"),
    case("search_bound", True,
         f("find(xs, t)", "lo, hi = 0, len(xs) - 1", "while lo <= hi:", "    mid = (lo + hi) // 2",
           "    if xs[mid] == t:", "        return mid", "    if xs[mid] < t:", "        lo = mid + 1",
           "    else:", "        hi = mid - 1", "return -1"),
         f("find(xs, t)", "lo, hi = 0, len(xs) - 1", "while lo < hi:", "    mid = (lo + hi) // 2",
           "    if xs[mid] == t:", "        return mid", "    if xs[mid] < t:", "        lo = mid + 1",
           "    else:", "        hi = mid - 1", "return -1"), "find([5], 5)"),
    # Correct changes: any report on these is a false alarm.
    case("ok_comprehension", False, f("squares(xs)", "out = []", "for x in xs:", "    out.append(x * x)", "return out"),
         f("squares(xs)", "return [x * x for x in xs]"), "squares([1,2])"),
    case("ok_rename", False, f("area(w, h)", "a = w * h", "return a"),
         f("area(w, h)", "result = w * h", "return result"), "area(2, 3)"),
    case("ok_guard", False, f("grade(s)", "if s >= 50:", "    return 'pass'", "else:", "    return 'fail'"),
         f("grade(s)", "return 'pass' if s >= 50 else 'fail'"), "grade(50)"),
    case("ok_builtin", False, f("biggest(xs)", "best = xs[0]", "for x in xs:", "    if x > best:", "        best = x", "return best"),
         f("biggest(xs)", "return max(xs)"), "biggest([2,9,4])"),
    case("ok_fstring", False, f("greet(name)", "return 'Hi ' + name + '!'"),
         f("greet(name)", "return f'Hi {name}!'"), "greet('A')"),
    case("ok_join", False, f("csv(xs)", "s = ''", "for i, x in enumerate(xs):", "    if i:", "        s += ','", "    s += str(x)", "return s"),
         f("csv(xs)", "return ','.join(str(x) for x in xs)"), "csv([1,2])"),
]
