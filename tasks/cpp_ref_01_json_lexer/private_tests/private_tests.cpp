#include "json_lexer.hpp"
#include <cassert>

int main() {
    std::string_view src = "{\n  \"key\": [-12.5e2, true, false, null],\n  \"msg\": \"a\\n\\\"b\\\"\"\n}";
    auto toks = lex_json(src);
    assert(toks.size() == 17);
    assert(toks[1].kind == TokenKind::String && toks[1].lexeme == "key" && toks[1].line == 2 && toks[1].col == 3);
    assert(toks[4].kind == TokenKind::Number && toks[4].lexeme == "-12.5e2");
    assert(toks[6].kind == TokenKind::Bool && toks[6].lexeme == "true");
    assert(toks[8].kind == TokenKind::Bool && toks[8].lexeme == "false");
    assert(toks[10].kind == TokenKind::Null && toks[10].lexeme == "null");
    assert(toks[15].kind == TokenKind::String && toks[15].lexeme == "a\n\"b\"");
    assert(toks[16].kind == TokenKind::RBrace);

    bool caught = false;
    try {
        lex_json("{\n  \"unterminated");
    } catch (const LexError& e) {
        caught = (e.line == 2 && e.col == 3);
    }
    assert(caught);

    bool caught_bad = false;
    try { lex_json("[1, @]"); } catch (const LexError& e) { caught_bad = (e.line == 1 && e.col == 5); }
    assert(caught_bad);
    return 0;
}
