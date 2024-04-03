import numpy as np
from mpi4py import MPI
from pprint import pprint
comm = MPI.COMM_WORLD

pprint("-" * 78)
pprint(" Running on %d cores" % comm.size)
pprint("-" * 78)

N = 100000
my_N = N // 8

# Attempt 1):  Change buffer size 
#max_message_size = 1000000  # Set the maximum message size according to your needs
# Create a receive buffer with a larger size
#recv_buffer = bytearray(max_message_size)  # Adjust the size as needed
#comm.Recv(recv_buffer, source=source_rank, tag=tag, status=status)
# end change buffer size 

# Attempt 2) try/except block
try:
    if comm.rank == 0:
        A = np.arange(N, dtype=np.float64)
    else:
        A = np.empty(N, dtype=np.float64)
    
    my_A = np.empty(my_N, dtype=np.float64)
    
    # Scatter data 
    comm.Scatter([A, MPI.DOUBLE], [my_A, MPI.DOUBLE])
    
    pprint("After Scatter:")
    for r in range(comm.size):
        if comm.rank == r:
            print("[%d] %s" % (comm.rank, len(my_A)))
        comm.Barrier()
    
    # Allgather data into A
    comm.Allgather([my_A, MPI.DOUBLE], [A, MPI.DOUBLE])
    
    pprint("After Allgather:")
    for r in range(comm.size):
        if comm.rank == r:
            print("[%d] %s" % (comm.rank, len(A)))
        comm.Barrier()
except MPI.Exception as mpi_err:
    print(" the error was ", mpi_err)
