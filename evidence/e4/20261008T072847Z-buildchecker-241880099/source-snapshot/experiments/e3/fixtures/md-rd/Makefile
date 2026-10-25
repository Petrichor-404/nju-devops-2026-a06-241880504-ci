CC = cc
CFLAGS = -O0 -Wall -Wextra

.PHONY: all clean
all: app

app: main.o
	$(CC) $(CFLAGS) main.o -o app

main.o: main.c unused.h
	$(CC) $(CFLAGS) -c main.c -o main.o

clean:
	rm -f main.o app
