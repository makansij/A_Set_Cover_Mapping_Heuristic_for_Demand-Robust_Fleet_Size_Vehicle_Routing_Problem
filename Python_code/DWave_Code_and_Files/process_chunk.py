input_data = [['a','f','d'], ['b','c', 'd']]
def process_chunk(include_list, chunk):
    print('i am processing chunk ', chunk)
    return [x for x in chunk if x in include_list]

def process_data(input_data):
    from mpi4py import MPI
    comm = MPI.COMM_WORLD
    size = comm.Get_size()
    rank = comm.Get_rank()

    data = None
    if rank == 0:
        data = input_data
        print('we will be scattering:', data)

    include_list = ['a','d','f']
    ### if I comment out the next line, nothing changes
    include_list = comm.bcast(include_list, root=0)
    data = comm.scatter(data, root=0)
    data = process_chunk(include_list, data)
    newData = comm.gather(data, root=0)

    if rank == 0:
        print('master:',newData)

    return

process_data(input_data)
