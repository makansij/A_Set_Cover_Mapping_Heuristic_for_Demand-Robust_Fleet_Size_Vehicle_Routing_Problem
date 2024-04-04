input_data = ['a','b','c','d','w','t','w','g','d','c','s','d','e','s','a','f','g','t','a','q','d','v','e','f','e','f','e']
def divide_list_into_chunks(lst, num_chunks):
    avg_chunk_size = len(lst) // num_chunks
    remainder = len(lst) % num_chunks

    chunks = []
    start = 0
    for i in range(num_chunks):
        chunk_size = avg_chunk_size + 1 if i < remainder else avg_chunk_size
        chunks.append(lst[start:start + chunk_size])
        start += chunk_size

    return chunks

# # Example usage:
# my_list = input_data #[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
# num_chunks = 3
# result = divide_list_into_chunks(my_list, num_chunks)

def process_chunk(chunk):
    return [x for x in chunk if x in ['a','d','f']]

def process_data(input_data):
    from mpi4py import MPI
    comm = MPI.COMM_WORLD
    size = comm.Get_size()
    rank = comm.Get_rank()

    data = None
    if rank == 0:
        data = divide_list_into_chunks(input_data, size)
        print('we will be scattering:',data)

    data = comm.scatter(data, root=0)
    data = process_chunk(data)
    newData = comm.gather(data, root=0)

    if rank == 0:
        print('master:',newData)

    return

process_data(input_data)
