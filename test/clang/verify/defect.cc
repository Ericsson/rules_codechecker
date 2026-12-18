// Defects that compile warning free, even with -Wall -Wextra:
// the integer division is reported by clang-tidy (bugprone-integer-division),
// the null dereference by the static analyzer (core.NullDereference)
double half()
{
    return 1 / 2;
}

int deref()
{
    int *null_pointer = 0;
    return *null_pointer;
}
