#include "json_lexer.hpp"
#include <cassert>

int main() {
    auto toks = lex_json("{}");
    assert(toks.size() == 2 && toks[0].kind == TokenKind::LBrace && toks[1].kind == TokenKind::RBrace);
    return 0;
}
