#pragma once
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

enum class TokenKind { LBrace, RBrace, LBracket, RBracket, Colon, Comma, String, Number, Bool, Null };

struct Token {
    TokenKind kind;
    std::string lexeme;
    size_t line;
    size_t col;
};

struct LexError : public std::runtime_error {
    size_t line;
    size_t col;
    LexError(size_t l, size_t c, const std::string& msg) : std::runtime_error(msg), line(l), col(c) {}
};

inline std::vector<Token> lex_json(std::string_view input) {
    std::vector<Token> out;
    for (size_t i = 0; i < input.size(); ++i) {
        char ch = input[i];
        if (ch == '{') out.push_back({TokenKind::LBrace, "{", 1, i + 1});
        else if (ch == '}') out.push_back({TokenKind::RBrace, "}", 1, i + 1});
        else if (ch == ':') out.push_back({TokenKind::Colon, ":", 1, i + 1});
    }
    return out;
}
