import pathlib, sys
GOLD = r'''#pragma once
#include <cctype>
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
    size_t i = 0, n = input.size(), line = 1, col = 1;
    auto advance = [&](size_t count = 1) {
        for (size_t k = 0; k < count && i < n; ++k) {
            if (input[i] == '\n') { ++line; col = 1; } else { ++col; }
            ++i;
        }
    };

    while (i < n) {
        char c = input[i];
        if (c == ' ' || c == '\t' || c == '\r' || c == '\n') { advance(); continue; }
        size_t sl = line, sc = col;
        if (c == '{') { out.push_back({TokenKind::LBrace, "{", sl, sc}); advance(); }
        else if (c == '}') { out.push_back({TokenKind::RBrace, "}", sl, sc}); advance(); }
        else if (c == '[') { out.push_back({TokenKind::LBracket, "[", sl, sc}); advance(); }
        else if (c == ']') { out.push_back({TokenKind::RBracket, "]", sl, sc}); advance(); }
        else if (c == ':') { out.push_back({TokenKind::Colon, ":", sl, sc}); advance(); }
        else if (c == ',') { out.push_back({TokenKind::Comma, ",", sl, sc}); advance(); }
        else if (c == '"') {
            advance();
            std::string val;
            bool closed = false;
            while (i < n) {
                char ch = input[i];
                if (ch == '\\') {
                    advance();
                    if (i >= n) throw LexError(sl, sc, "unterminated escape");
                    char esc = input[i];
                    if (esc == '"') val.push_back('"');
                    else if (esc == '\\') val.push_back('\\');
                    else if (esc == 'n') val.push_back('\n');
                    else if (esc == 't') val.push_back('\t');
                    else if (esc == 'r') val.push_back('\r');
                    else throw LexError(line, col, "invalid escape sequence");
                    advance();
                } else if (ch == '"') {
                    advance();
                    closed = true;
                    break;
                } else if (ch == '\n') {
                    throw LexError(sl, sc, "newline in string literal");
                } else {
                    val.push_back(ch);
                    advance();
                }
            }
            if (!closed) throw LexError(sl, sc, "unterminated string literal");
            out.push_back({TokenKind::String, std::move(val), sl, sc});
        } else if (c == '-' || std::isdigit(static_cast<unsigned char>(c))) {
            size_t start = i;
            if (input[i] == '-') advance();
            if (i >= n || !std::isdigit(static_cast<unsigned char>(input[i]))) {
                throw LexError(sl, sc, "invalid number");
            }
            while (i < n && std::isdigit(static_cast<unsigned char>(input[i]))) advance();
            if (i < n && input[i] == '.') {
                advance();
                if (i >= n || !std::isdigit(static_cast<unsigned char>(input[i]))) throw LexError(sl, sc, "invalid fraction");
                while (i < n && std::isdigit(static_cast<unsigned char>(input[i]))) advance();
            }
            if (i < n && (input[i] == 'e' || input[i] == 'E')) {
                advance();
                if (i < n && (input[i] == '+' || input[i] == '-')) advance();
                if (i >= n || !std::isdigit(static_cast<unsigned char>(input[i]))) throw LexError(sl, sc, "invalid exponent");
                while (i < n && std::isdigit(static_cast<unsigned char>(input[i]))) advance();
            }
            out.push_back({TokenKind::Number, std::string(input.substr(start, i - start)), sl, sc});
        } else if (input.substr(i).starts_with("true")) {
            out.push_back({TokenKind::Bool, "true", sl, sc}); advance(4);
        } else if (input.substr(i).starts_with("false")) {
            out.push_back({TokenKind::Bool, "false", sl, sc}); advance(5);
        } else if (input.substr(i).starts_with("null")) {
            out.push_back({TokenKind::Null, "null", sl, sc}); advance(4);
        } else {
            throw LexError(sl, sc, "unexpected character");
        }
    }
    return out;
}
'''
pathlib.Path(sys.argv[1], "include", "json_lexer.hpp").write_text(GOLD, encoding="utf-8")
