/*
 * 三阶段样本（雾载·多阶段拼序）：
 * 正文被拆成 EARLY / MID / LATE 三段，逐段解码后在运行时拼回。
 * 本样本刻意让「迹事件的到达序」与「阶段依赖的拓扑序」错开：
 *   - 依赖：mid 依赖 early，late 依赖 mid；
 *   - 到达：early、late、mid（late 的落盘回调比 mid 先到，属并发解码伪影）。
 * 因此按到达序拼与按依赖序拼得到不同正文，用于对拍两种拼序策略。
 * 明文/关键点均以 XOR 0x5A 编码，不在二进制里以字面量出现。
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* "EARLY|" XOR 0x5A */
static const unsigned char EARLY_ENC[] = {
    0x1f, 0x1b, 0x08, 0x16, 0x03, 0x26
};
/* "MID|" XOR 0x5A */
static const unsigned char MID_ENC[] = {
    0x17, 0x13, 0x1e, 0x26
};
/* "LATE|" XOR 0x5A */
static const unsigned char LATE_ENC[] = {
    0x16, 0x1b, 0x0e, 0x1f, 0x26
};

/* "early-mark" XOR 0x5A */
static const unsigned char KP_EARLY[] = {
    0x3f, 0x3b, 0x28, 0x36, 0x23, 0x77, 0x37, 0x3b, 0x28, 0x31
};
/* "mid-mark" XOR 0x5A */
static const unsigned char KP_MID[] = {
    0x37, 0x33, 0x3e, 0x77, 0x37, 0x3b, 0x28, 0x31
};
/* "late-mark" XOR 0x5A */
static const unsigned char KP_LATE[] = {
    0x36, 0x3b, 0x2e, 0x3f, 0x77, 0x37, 0x3b, 0x28, 0x31
};

static void xor_copy(const unsigned char *enc, size_t n, unsigned char *out) {
    for (size_t i = 0; i < n; i++) out[i] = (unsigned char)(enc[i] ^ 0x5A);
    out[n] = 0;
}

/* 事件行同时声明本阶段的依赖（deps）与角色（role=payload 表示它是正文档）。 */
static void trace_event(const char *stage, const unsigned char *buf, size_t n,
                        const char *deps, const char *role) {
    const char *path = getenv("FOGLOAD_TRACE");
    if (!path || !getenv("FOGLOAD_DUMP")) return;
    FILE *f = fopen(path, "a");
    if (!f) return;
    fprintf(f, "EVENT stage=%s len=%zu deps=%s role=%s\n", stage, n, deps, role);
    fputs("HEX ", f);
    for (size_t i = 0; i < n; i++) fprintf(f, "%02x", buf[i]);
    fputc('\n', f);
    fclose(f);
}

static void trace_keypoint(const unsigned char *mark, size_t n) {
    const char *path = getenv("FOGLOAD_TRACE");
    if (!path || !getenv("FOGLOAD_DUMP")) return;
    FILE *f = fopen(path, "a");
    if (!f) return;
    unsigned char k[sizeof(unsigned char) * n + 1];
    for (size_t i = 0; i < n; i++) k[i] = (unsigned char)(mark[i] ^ 0x5A);
    k[n] = 0;
    fputs("KEYPOINT ", f);
    fputs((const char *)k, f);
    fputc('\n', f);
    fclose(f);
}

int main(void) {
    unsigned char early[sizeof(EARLY_ENC) + 1];
    unsigned char mid[sizeof(MID_ENC) + 1];
    unsigned char late[sizeof(LATE_ENC) + 1];

    /* 依赖意义上的处理顺序：early -> mid -> late */
    xor_copy(EARLY_ENC, sizeof(EARLY_ENC), early);
    xor_copy(MID_ENC, sizeof(MID_ENC), mid);
    xor_copy(LATE_ENC, sizeof(LATE_ENC), late);

    /* 到达意义上的落盘顺序：early、late、mid（late 回调先于 mid） */
    trace_event("early", early, sizeof(EARLY_ENC), "-", "payload");
    trace_keypoint(KP_EARLY, sizeof(KP_EARLY));
    trace_event("late", late, sizeof(LATE_ENC), "mid", "payload");
    trace_keypoint(KP_LATE, sizeof(KP_LATE));
    trace_event("mid", mid, sizeof(MID_ENC), "early", "payload");
    trace_keypoint(KP_MID, sizeof(KP_MID));

    puts("sample_gamma:done");
    return 0;
}
