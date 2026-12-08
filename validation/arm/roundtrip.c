#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include "ptenc.h"

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    char reason[256] = {0};
    Ptenc *encoder = ptenc_create(PTENC_CODEC_AC3, 48000, 6, 448000, atoi(argv[1]), reason, sizeof(reason));
    if (!encoder) { fprintf(stderr, "%s\n", reason); return 3; }
    int16_t input[6 * 240];
    uint8_t output[2 * 6144];
    size_t samples;
    while ((samples = fread(input, 6 * sizeof(int16_t), 240, stdin)) > 0) {
        int n = ptenc_encode(encoder, input, (int)samples, output, sizeof(output));
        if (n < 0 || fwrite(output, 1, n, stdout) != (size_t)n) return 4;
    }
    ptenc_destroy(encoder);
    return ferror(stdin) || fflush(stdout) != 0;
}
