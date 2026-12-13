#include "types.h"
#include "x86.h"
#include "defs.h"
#include "date.h"
#include "param.h"
#include "memlayout.h"
#include "mmu.h"
#include "proc.h"

int sys_fork(void) { return fork(); }

int sys_exit(void) {
  int status;
  if (argint(0, &status) < 0)
    return -1;
  status = (status & 0xff) << 8;
  exit(status);
  return 0; // not reached
}

int sys_wait(void) {
  int *status;
  int valor;
  if (argint(0, &valor) < 0)
    return -1;
  if (valor == 0)
    return wait(0);
  if (argptr(0, (void **)&status, sizeof(int)) < 0)
    return -1;
  return wait(status);
}

int sys_kill(void) {
  int pid;

  if (argint(0, &pid) < 0)
    return -1;
  return kill(pid);
}

int sys_getpid(void) { return myproc()->pid; }

int sys_sbrk(void) {
  uint addr;
  int n;

  if (argint(0, &n) < 0)
    return -1;
  addr = myproc()->sz;

  // #ifdef LAZY_ALLOC
  // if n > 0: caso lazy
  // myproc()->sz +=n;
  if (n > 0) {
    if (addr + (uint)n >= KERNBASE || addr + (uint)n < addr)
      return -1;
    myproc()->sz += n;
  } else if (n < 0) {
    if ((uint)(-n) > (uint)addr)
      return -1;
    if (growproc(n) < 0)
      return -1;
  }
  // if n < 0: caso normal, growproc()
  // #else
  //   if (growproc(n) < 0)
  //     return -1;
  // #endif
  return addr;
}

int sys_sleep(void) {
  int n;
  uint ticks0;

  if (argint(0, &n) < 0)
    return -1;
  acquire(&tickslock);
  ticks0 = ticks;
  while (ticks - ticks0 < n) {
    if (myproc()->killed) {
      release(&tickslock);
      return -1;
    }
    sleep(&ticks, &tickslock);
  }
  release(&tickslock);
  return 0;
}

// return how many clock tick interrupts have occurred
// since start.
int sys_uptime(void) {
  uint xticks;

  acquire(&tickslock);
  xticks = ticks;
  release(&tickslock);
  return xticks;
}

int sys_date(void) {
  struct rtcdate *r;
  if (argptr(0, (void **)&r, sizeof(struct rtcdate)) < 0)
    return -1;

  cmostime(r);
  return 0;
}

int sys_getprio(void) {
  int pid;

  if (argint(0, &pid) < 0)
    return -1;
  return getprio(pid);
}

int sys_setprio(void) {
  int pid, prio;

  if (argint(0, &pid) < 0 || argint(1, &prio) < 0)
    return -1;
  return setprio(pid, (uint)prio);
}