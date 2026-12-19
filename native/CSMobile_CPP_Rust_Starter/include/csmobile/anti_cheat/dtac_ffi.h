#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
uint32_t dtac_abi_version(void);
int32_t dtac_initialize(void);
int32_t dtac_verify_file_sha256(const char* path, const char* expected_hex);
int32_t dtac_record_event(uint32_t severity, const char* message);
const char* dtac_last_error(void);
void dtac_shutdown(void);
#ifdef __cplusplus
}
#endif