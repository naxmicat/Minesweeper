import torch
import torch.nn as nn
import warnings


class ConvBlock(nn.Module):
    def __init__(self, dim_seq):
        """
        A sequential embedding + conv model to produce features for final classifier
        :param dim_seq: list of uints, first element is embedding_dim, than consecutive out_features for Conv layers
        """
        super().__init__()
        layers = []
        for i in range(len(dim_seq)):
            if i:
                layers.append(nn.Conv2d(
                    dim_seq[i-1], dim_seq[i], kernel_size=3, padding='same'
                ))
                layers.append(nn.ReLU())
            else:
                self.embedding = nn.Embedding(num_embeddings=11, embedding_dim=dim_seq[i])
        self.net = nn.Sequential(*layers)

    def forward(self, x):
        """
        :param x: Tensor of shape (batch_size, H, W) of cell indices (up to 11)
        :return: Tensor of shape (batch_size, last layer out_channels, H, W) for features
        """
        return self.net(self.embedding(x).permute(0, 3, 1, 2))


class MinesweeperCNNHead(nn.Module):

    _ensemble_config = {
        'valid_degrees':   (0,                       1,                             2,                               3),
        'functions':    (None,              torch.flip,                    torch.flip,                     torch.rot90),
        'trans_params': (None,        dict(dims=(1, )),              dict(dims=(2, )),          dict(k=1, dims=(1, 2))),
        'inv_params':   (None,        dict(dims=(1, )),              dict(dims=(2, )),          dict(k=3, dims=(1, 2))),
    }

    def __init__(self, dim_seq):
        """
        A classifier model that returns tuple of (prediction for cells to be safe, ... to be mined)
        :param dim_seq: param to initialize ConvBlock
        """
        super().__init__()
        self.conv_block = ConvBlock(dim_seq)
        self.safe_head = nn.Conv2d(dim_seq[-1], 1, kernel_size=1)
        self.mine_head = nn.Conv2d(dim_seq[-1], 1, kernel_size=1)

    def forward(self, x):
        """
        :param x: Tensor of shape (batch_size, H, W) of cell indices (up to 11)
        :return: tuple (safe predictions, mines predictions)
        """
        features = self.conv_block(x)
        safe = self.safe_head(features).squeeze(1)
        mines = self.mine_head(features).squeeze(1)
        return safe, mines

    def ensemble_forward(self, x, degree):
        """
        Method that uses flipping and rotation for augment the input data to get free-ensemble predictions
        Use degree param to expand initial data size up to '2**degree' times (max=8)
        :param x: Tensor of shape (batch_size, H, W) of cell indices (up to 11)
        :param degree: int [0-3]
        :return: tuple (safe predictions, mines predictions)

        Warning:
            Potential Data Leakage during VALIDATION. Rotations and flips can reproduce
            exact states used during training (due to symmetry-based data augmentation).
        """
        if self.training:
            warnings.warn(
                "'.ensemble_forward()' is not available during '.training'. Returning default '.forward()'",
                stacklevel=2
            )
            return self.forward(x)
        degree = self._check_degree_arg(degree)
        return tuple(self._ensemble_forward(x, degree))

    def deep_forward(self, x, ensemble_degree=0, padding=1, max_depth=1, threshold=0):
        """
        A method that iteratively updates initial x-tensor cells with flags (if at least one mine was predicted)
        Supports ensemble method and can not be used during training too

        Args:
            x (torch.Tensor): Cell index tensor (Batch, H, W).
            ensemble_degree (int): ensemble method param (check '.ensemble_forward')
            padding (int): used to inform method about manual padding (closed cells frame above initial x)
            max_depth (int): Depth of recursion. (0, None, 'inf', 'max') to set max
            threshold (float): classification threshold

        Notice:
            1. The second output tensor (mined) automatically cropped (due to padding).
            2. It is a bool tensor now (due to auto classification)
            3. You will need special 'closed_mask', which is the third output, for safe-logits.
            4. You don't need any closed mask for mined-tensor
        """
        if self.training:
            warnings.warn(
                "'.iterative_inference()' is not available during '.training'. Returning default '.forward()'",
                stacklevel=2
            )
            return self.forward(x)
        padding = self._check_padding_arg(x, padding)
        max_depth = self._check_depth_arg(max_depth)
        threshold = self._check_threshold_arg(threshold)
        ensemble_degree = self._check_degree_arg(ensemble_degree)
        return self._deep_forward(x, ensemble_degree, padding, max_depth, threshold)

    def _ensemble_forward(self, x, degree):
        """
        A recursive generator for implementing Test-Time Augmentation (TTA)

        Uses the symmetry of the D4 (square) group to improve prediction accuracy.
        At each recursion level (from degree to 1), the batch is doubled by applying
        another transformation (reflection or rotation), passed through the network,
        and then the results are averaged with the inverse transformation.

        Operational logic:
            1. Base case (degree=0): Returns the pure predictions of 'self.forward(x)'.
            2. Recursive step:
                - Generates a transformed version of the input x_trans.
                - Concatenates the original and transformed inputs into a single batch (2 * batch_size).
                - Transfers control to the lower level (degree - 1).
                - Receives the output, divides it in half, "unfolds" the other half
                  with the inverse function, and returns the average.

        Args:
            x (torch.Tensor): Cell index tensor (Batch, H, W).
            degree (int): Current recursion depth (number of transformations).
                3: x8 batch (90-degree rotations)
                2: x4 batch (Horizontal reflections)
                1: x2 batch (Vertical reflections)
                0: x1 batch (Original)

        Yields:
            torch.Tensor: Alternately averaged prediction tensors (safe, mines).
        """
        if degree == 0:
            for out in self.forward(x):
                yield out
            return
        # creating transformed current X using self._ensemble_config rule-table
        x_trans = self._ensemble_config['functions'][degree](x, **self._ensemble_config['trans_params'][degree])
        for out in self._ensemble_forward(torch.cat([x, x_trans]), degree - 1):
            y, y_trans = out.chunk(2)
            # invert transformation of second Y using self._ensemble_config rule-table
            y_trans = self._ensemble_config['functions'][degree](y_trans, **self._ensemble_config['inv_params'][degree])
            yield (y + y_trans) / 2

    def _deep_forward(self, x, ensemble_degree, padding, max_depth, threshold):
        """
         Operational logic:
            1. predicts safe and mines with default (or ensemble) forward
            2. if mines were find (logits > threshold), we were adding flags to our x
            3. repeating steps 1 and 2 until the maximum depth is reached or new mines are found
            4. return safe tensor, flags tensor and mask of closed cells of the last iteration

        :params: check self.deep_forward
        :return:
            1. logits x-like tensor of safe cells
            2. boolean cropped tensor of predicted mines
            3. mask of closed cells on last iteration (is used to multiply by safe-predictions)
        """
        n_depth, safe, closed = max_depth, None, None
        while n_depth > 0 or max_depth == 0:
            n_depth -= 1
            closed = x[:, padding: -padding, padding: -padding] == 9
            safe, mined = self._ensemble_forward(x, degree=ensemble_degree)
            new_flags = (mined[:, padding: -padding, padding: -padding] > threshold) * closed
            if not torch.any(new_flags):
                break
            x[:, padding: -padding, padding: -padding][new_flags] = 10
        return safe, x[:, padding: -padding, padding: -padding] == 10, closed

    def _check_degree_arg(self, degree):
        try:
            degree = int(degree)
            if degree not in self._ensemble_config['valid_degrees']:
                raise ValueError
        except ValueError:
            warnings.warn(
                f"'.ensemble_forward()' degree param must be one of those INTEGERS: "
                f"{self._ensemble_config['valid_degrees']}. Degree was automatically set to 0",
                stacklevel=2
            )
            return 0
        return degree

    @staticmethod
    def _check_padding_arg(x, padding):
        if padding in (0, None, 'same', 'none'):
            return 0
        try:
            padding = int(padding)
        except ValueError:
            warnings.warn(
                f"'padding' param must be positive int or zero. Automatically set to 0",
                stacklevel=2
            )
            return 0
        assert min(x.shape[1:]) > padding * 2, f'Too large padding'
        return padding

    @staticmethod
    def _check_depth_arg(depth):
        if depth in (0, None, 'inf', 'max'):
            return 0
        try:
            n_depth = int(depth)
            if n_depth < 0:
                raise ValueError
        except ValueError:
            warnings.warn(
                f"'depth' param must be positive int or zero,. Automatically set to 1",
                stacklevel=2
            )
            return 1
        return n_depth

    @staticmethod
    def _check_threshold_arg(threshold):
        try:
            threshold = float(threshold)
        except ValueError:
            warnings.warn(
                f"'threshold' param must be float. Automatically set to 0.0",
                stacklevel=2
            )
            return 0.0
        return threshold
