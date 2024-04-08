import copy
input_data = ['a','b','c','d','w','t','w','g','d','c','s','d','e','s','a','f','g','t','a','q','d','v','e','f','e','f','e']
input_data_2 = [['a','b','c','d','w','t','w','g','d','c','s','d','e','s','a','f','g','t','a','q','d','v','e','f','e','f','e'],['a','b','c','d','w','t','w','g','d','c','s','d','e','s','a','f','g','t','a','q','d','v','e','f','e','f','e']]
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

def process_chunk(chunk):
    print('i am processing chunk ', chunk)
    #return [x for x in chunk if x in include_list]
    if chunk==[]:
        return chunk
    else:
        return chunk[:-1]

def process_data(input_data):
    from mpi4py import MPI
    comm = MPI.COMM_WORLD
    size = comm.Get_size()
    rank = comm.Get_rank()

    data = None
    if rank == 0:
        data = divide_list_into_chunks(input_data, size)
        print('we will be scattering:', data)

    #include_list = ['a','d','f']
    #include_list = comm.bcast(include_list, root=0)
    #print('rank = ', rank, ' and include_list is ', include_list)
    data = comm.scatter(data, root=0)
    data = process_chunk(data)
    newData = comm.gather(data, root=0)

    if rank == 0:
        final_list=[]
        for alist in newData:
            final_list.extend(alist)

        print('master:',final_list)
        return final_list, rank

    return [], rank

def main(input_data):
    final_data = copy.deepcopy(input_data)
    while final_data!=[]:
 
        processed_data, rank = process_data(final_data)
        if rank==0:
            final_data = processed_data

    print('finally finished')
    return 

#process_data(input_data)
main(input_data)
