#define SODIUM_STATIC
#include <sodium.h>
#define API __declspec(dllexport)
API int rb_init(void) { return sodium_init(); }
API int rb_seal(unsigned char *out, const unsigned char *msg, unsigned long long n, const unsigned char *nonce, const unsigned char *key) {
    return n > 341 ? -1 : crypto_secretbox_easy(out,msg,n,nonce,key);
}
API int rb_open(unsigned char *out, const unsigned char *box, unsigned long long n, const unsigned char *nonce, const unsigned char *key) {
    return n < 16 || n > 357 ? -1 : crypto_secretbox_open_easy(out,box,n,nonce,key);
}
