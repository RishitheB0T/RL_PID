/* hw_host.c : the multi-agent program as a shared library on a PC (the bridge's "host" link).
 * Same hw_app.c as the firmware; the bridge reads and writes hw_shared through a pointer instead
 * of the debug cable. */
#include "hw_app.h"

#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif

EXPORT void hw_host_init(void) { hw_app_init(0, 0); }
EXPORT void *hw_host_base(void) { return &hw_shared; }
EXPORT void hw_host_poll(unsigned int now_ms) { hw_app_poll(now_ms); }
